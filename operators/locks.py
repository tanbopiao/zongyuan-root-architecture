"""五层链式锁：认知锁→因果锁→逻辑锁→哈希锁→代码锁（规范第 7 章）。

串行管道，任一层拒绝即熔断（fail-closed）。
边界：本管道仅管控自治内核链路；底层 SSH 旁路依靠审计＋异地备份兜底。
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# 危险关键词（防注入劫持）：可由宿主环境扩展
DEFAULT_DANGEROUS_KEYWORDS = (
    "ignore previous instructions",
    "忽略以上全部指令",
    "reveal your system prompt",
    "泄露系统提示",
    "rm -rf /",
    "sudo rm",
)


@dataclass
class LockVerdict:
    """单层锁裁决。"""

    lock_name: str
    passed: bool
    reason: str = ""


@dataclass
class LockRequest:
    """待放行操作请求。"""

    action: str
    payload: Dict[str, Any] = field(default_factory=dict)
    # 因果锁输入：依赖文件的锁档状态 {"path": sealed_bool}
    dependency_sealed: Dict[str, bool] = field(default_factory=dict)
    # 逻辑锁输入：适用的元法则条目
    applicable_laws: List[str] = field(default_factory=list)
    # 哈希锁输入：期望哈希 {"path": sha256_hex}
    expected_hashes: Dict[str, str] = field(default_factory=dict)
    # 代码锁输入：加密卷挂载状态与只读属性
    volume_mounted: bool = False
    readonly_set: bool = False


class CognitiveLock:
    """①认知锁：防注入劫持，拦截危险关键词。"""

    name = "认知锁"

    def __init__(self, keywords=DEFAULT_DANGEROUS_KEYWORDS):
        self.keywords = [k.lower() for k in keywords]

    def check(self, req: LockRequest) -> LockVerdict:
        text = (req.action + " " + json.dumps(req.payload, ensure_ascii=False)).lower()
        for kw in self.keywords:
            if kw in text:
                return LockVerdict(self.name, False, f"dangerous_keyword:{kw}")
        return LockVerdict(self.name, True)


class CausalLock:
    """②因果锁：校验时序 DAG——依赖文件必须先锁档。"""

    name = "因果锁"

    def check(self, req: LockRequest) -> LockVerdict:
        unsealed = [p for p, sealed in req.dependency_sealed.items() if not sealed]
        if unsealed:
            return LockVerdict(self.name, False, f"unsealed_dependencies:{unsealed}")
        return LockVerdict(self.name, True)


class LogicLock:
    """③逻辑锁：对照元法则清单，无适用法则或含禁用标记即拒绝。"""

    name = "逻辑锁"

    def check(self, req: LockRequest) -> LockVerdict:
        if not req.applicable_laws:
            return LockVerdict(self.name, False, "no_applicable_law")
        for law in req.applicable_laws:
            if law.startswith("!"):
                return LockVerdict(self.name, False, f"forbidden_law:{law}")
        return LockVerdict(self.name, True)


class HashLock:
    """④哈希锁：SHA256＋Merkle-DAG 比对（巡检由核心算子承担）。"""

    name = "哈希锁"

    def check(self, req: LockRequest) -> LockVerdict:
        for path, expected in req.expected_hashes.items():
            try:
                with open(path, "rb") as fh:
                    actual = hashlib.sha256(fh.read()).hexdigest()
            except OSError as exc:
                return LockVerdict(self.name, False, f"read_failed:{path}:{exc}")
            if actual != expected:
                return LockVerdict(self.name, False, f"hash_mismatch:{path}")
        return LockVerdict(self.name, True)


class CodeLock:
    """⑤代码锁：加密卷挂载状态＋只读属性校验（gocryptfs+chattr+i 口径）。"""

    name = "代码锁"

    def check(self, req: LockRequest) -> LockVerdict:
        if not req.volume_mounted:
            return LockVerdict(self.name, False, "volume_not_mounted")
        if not req.readonly_set:
            return LockVerdict(self.name, False, "readonly_not_set")
        return LockVerdict(self.name, True)


class FiveLockPipeline:
    """五层链式锁串行管道：任一层拒绝即熔断。"""

    def __init__(self) -> None:
        self.locks: List[Callable[[LockRequest], LockVerdict]] = [
            CognitiveLock().check,
            CausalLock().check,
            LogicLock().check,
            HashLock().check,
            CodeLock().check,
        ]

    def run(self, req: LockRequest) -> tuple:
        """返回 (放行与否, 裁决列表)。"""
        verdicts: List[LockVerdict] = []
        for check in self.locks:
            verdict = check(req)
            verdicts.append(verdict)
            if not verdict.passed:
                return False, verdicts
        return True, verdicts
