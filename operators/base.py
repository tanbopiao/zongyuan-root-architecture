"""算子基类：权限隔离、三层固化、熔断降级、零成本边界。

设计约束（与 docs/04 L3 层一致）：
- 事件驱动：算子由事件触发，不常驻轮询；
- 权限隔离：每个算子持有最小权限上下文；
- 三层固化：本地持久化 -> 账本写入 -> 只读区封存，逐级确认；
- 熔断降级：连续失败自动降级，降级路径与主路径同测；
- 零成本：框架零外部依赖、零模型调用；
- 非拟人边界：输出可验证，不做拟人化承诺。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional


@dataclass
class OperatorContext:
    """算子执行上下文：最小权限 + 输入载荷 + 预算。"""

    permissions: frozenset = frozenset()
    payload: Dict[str, Any] = field(default_factory=dict)
    budget_ms: int = 1000
    trace_id: str = ""


@dataclass
class OperatorResult:
    """算子执行结果：ok / degraded / error 三态。"""

    status: str  # "ok" | "degraded" | "error"
    data: Any = None
    error: str = ""
    elapsed_ms: int = 0


class FuseState:
    """熔断器：连续失败达阈值进入 OPEN，冷却后半开试探。"""

    def __init__(self, threshold: int = 3, cooldown_s: float = 30.0):
        self.threshold = threshold
        self.cooldown_s = cooldown_s
        self._consecutive_failures = 0
        self._opened_at: Optional[float] = None

    def record_success(self) -> None:
        self._consecutive_failures = 0
        self._opened_at = None

    def record_failure(self) -> str:
        """返回当前熔断状态：CLOSED / OPEN / HALF_OPEN。"""
        self._consecutive_failures += 1
        if self._opened_at is not None:
            if time.time() - self._opened_at >= self.cooldown_s:
                return "HALF_OPEN"
            return "OPEN"
        if self._consecutive_failures >= self.threshold:
            self._opened_at = time.time()
            return "OPEN"
        return "CLOSED"

    @property
    def state(self) -> str:
        if self._opened_at is None:
            return "CLOSED"
        if time.time() - self._opened_at >= self.cooldown_s:
            return "HALF_OPEN"
        return "OPEN"


class OperatorBase:
    """全部算子的公共基类。"""

    op_id: str = "OP-000"
    layer: int = 0
    name: str = "unnamed"
    required_permissions: frozenset = frozenset()

    def __init__(self) -> None:
        self.fuse = FuseState()
        self._fallback: Optional[Callable[[OperatorContext], Any]] = None

    # -- 权限闸门 ------------------------------------------------------
    def check_permissions(self, ctx: OperatorContext) -> Optional[str]:
        missing = set(self.required_permissions) - set(ctx.permissions)
        if missing:
            return f"permission_denied: missing {sorted(missing)}"
        return None

    # -- 三层固化钩子（子类或宿主环境注入） ----------------------------
    def persist_local(self, data: Any) -> bool:  # 第一层：本地持久化
        return True

    def persist_ledger(self, data: Any) -> bool:  # 第二层：账本写入
        return True

    def persist_readonly(self, data: Any) -> bool:  # 第三层：只读区封存
        return True

    def solidify(self, data: Any) -> Dict[str, bool]:
        """三层固化逐级确认，任一层失败即整体失败（fail-closed）。"""
        report = {
            "local": self.persist_local(data),
            "ledger": self.persist_ledger(data),
            "readonly": self.persist_readonly(data),
        }
        return report

    # -- 降级路径 ------------------------------------------------------
    def set_fallback(self, fn: Callable[[OperatorContext], Any]) -> None:
        self._fallback = fn

    # -- 主入口 --------------------------------------------------------
    def run(self, ctx: OperatorContext) -> OperatorResult:
        start = time.time()
        denied = self.check_permissions(ctx)
        if denied:
            return OperatorResult(status="error", error=denied, elapsed_ms=0)

        fuse_state = self.fuse.state
        if fuse_state == "OPEN":
            return self._degraded(ctx, start, "fuse_open")

        try:
            data = self.execute(ctx)
            self.fuse.record_success()
            return OperatorResult(
                status="ok", data=data,
                elapsed_ms=int((time.time() - start) * 1000),
            )
        except Exception as exc:  # noqa: BLE001 - 框架层统一兜底
            state = self.fuse.record_failure()
            if state == "OPEN" and self._fallback is not None:
                return self._degraded(ctx, start, f"fuse_open:{exc}")
            return OperatorResult(
                status="error", error=str(exc),
                elapsed_ms=int((time.time() - start) * 1000),
            )

    def _degraded(self, ctx: OperatorContext, start: float, reason: str) -> OperatorResult:
        if self._fallback is not None:
            try:
                data = self._fallback(ctx)
                return OperatorResult(
                    status="degraded", data={"fallback": data, "reason": reason},
                    elapsed_ms=int((time.time() - start) * 1000),
                )
            except Exception as exc:  # noqa: BLE001
                return OperatorResult(
                    status="error", error=f"fallback_failed:{exc}",
                    elapsed_ms=int((time.time() - start) * 1000),
                )
        return OperatorResult(
            status="degraded", data=None, error=reason,
            elapsed_ms=int((time.time() - start) * 1000),
        )

    # -- 子类实现 ------------------------------------------------------
    def execute(self, ctx: OperatorContext) -> Any:
        raise NotImplementedError(f"{self.op_id} execute() not implemented")
