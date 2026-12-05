"""六个核心算子（规范第 8 章工程底座）：

巡检 / Merkle / eFuse / 五层锁 / Lv8 锁档 / 熔断恢复。
全部继承 OperatorBase，复用权限闸门、三层固化与熔断降级。
"""
from __future__ import annotations

import hashlib
import os
from typing import Any, Dict, List

from .base import OperatorBase, OperatorContext, OperatorResult
from .locks import FiveLockPipeline, LockRequest
from .merkle import leaf_hash, merkle_root


class HashPatrolOperator(OperatorBase):
    """巡检测算子：对登记路径做 SHA256 全域比对，篡改即报。"""

    op_id = "CORE-001"
    layer = 1
    name = "hash-patrol"
    required_permissions = frozenset({"fs.read"})

    def __init__(self, baseline: Dict[str, str] = None):
        super().__init__()
        self.baseline = baseline or {}

    def execute(self, ctx: OperatorContext) -> Any:
        results: Dict[str, str] = {}
        for path, expected in self.baseline.items():
            with open(path, "rb") as fh:
                actual = hashlib.sha256(fh.read()).hexdigest()
            results[path] = "ok" if actual == expected else f"TAMPERED:{actual}"
        tampered = [p for p, s in results.items() if s != "ok"]
        if tampered:
            raise RuntimeError(f"tamper_detected:{tampered}")
        return results


class MerkleAnchorOperator(OperatorBase):
    """Merkle 锚定算子：对内容集合求 Merkle 根，供哈希锁与账本引用。"""

    op_id = "CORE-002"
    layer = 2
    name = "merkle-anchor"
    required_permissions = frozenset({"fs.read"})

    def execute(self, ctx: OperatorContext) -> Any:
        paths: List[str] = ctx.payload.get("paths", [])
        leaves = []
        for p in sorted(paths):
            with open(p, "rb") as fh:
                leaves.append(leaf_hash(fh.read()))
        return {"root": merkle_root(leaves), "leaves": len(leaves)}


class EfuseAnchorOperator(OperatorBase):
    """eFuse 锚定算子（软件模拟）：一次性写入锚点值，写入后不可改。

    真实 eFuse 为硬件一次性可编程存储；本算子以进程内只读字典模拟
    「写入即固化」语义，用于公开仓自测与契约演示。
    """

    op_id = "CORE-003"
    layer = 2
    name = "efuse-anchor"
    required_permissions = frozenset({"efuse.write"})

    def __init__(self):
        super().__init__()
        self._burned: Dict[str, str] = {}

    def burn(self, key: str, value: str) -> bool:
        if key in self._burned:
            return self._burned[key] == value  # 已固化：同值幂等，异值拒绝
        self._burned[key] = value
        return True

    def execute(self, ctx: OperatorContext) -> Any:
        anchor_key = ctx.payload.get("key", "")
        anchor_value = ctx.payload.get("value", "")
        if not anchor_key:
            raise ValueError("anchor_key_required")
        ok = self.burn(anchor_key, anchor_value)
        if not ok:
            raise RuntimeError("efuse_already_burned_different_value")
        return {"key": anchor_key, "sealed": True}


class FiveLockOperator(OperatorBase):
    """五层锁算子：把 FiveLockPipeline 包装为标准算子入口。"""

    op_id = "CORE-004"
    layer = 3
    name = "five-locks"
    required_permissions = frozenset({"pipeline.execute"})

    def __init__(self):
        super().__init__()
        self.pipeline = FiveLockPipeline()

    def execute(self, ctx: OperatorContext) -> Any:
        req = LockRequest(
            action=ctx.payload.get("action", ""),
            payload=ctx.payload.get("payload", {}),
            dependency_sealed=ctx.payload.get("dependency_sealed", {}),
            applicable_laws=ctx.payload.get("applicable_laws", []),
            expected_hashes=ctx.payload.get("expected_hashes", {}),
            volume_mounted=ctx.payload.get("volume_mounted", False),
            readonly_set=ctx.payload.get("readonly_set", False),
        )
        passed, verdicts = self.pipeline.run(req)
        return {
            "passed": passed,
            "verdicts": [
                {"lock": v.lock_name, "passed": v.passed, "reason": v.reason}
                for v in verdicts
            ],
        }


class Lv8SealOperator(OperatorBase):
    """Lv8 锁档算子：对目标文件执行只读固化（软件层 chattr +i 口径模拟）。

    真实锁档在内核只读区执行；本算子提供锁档契约与状态登记，
    供公开仓自测与验收流程引用。
    """

    op_id = "CORE-005"
    layer = 4
    name = "lv8-seal"
    required_permissions = frozenset({"seal.execute"})

    def __init__(self):
        super().__init__()
        self._sealed: Dict[str, str] = {}

    def execute(self, ctx: OperatorContext) -> Any:
        paths: List[str] = ctx.payload.get("paths", [])
        sealed = {}
        for p in paths:
            if not os.path.exists(p):
                raise FileNotFoundError(p)
            with open(p, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
            self._sealed[p] = digest
            sealed[p] = digest
        return {"sealed": sealed, "count": len(sealed)}


class FuseRecoveryOperator(OperatorBase):
    """熔断恢复算子：冷却期后半开试探，成功则闭合熔断器。"""

    op_id = "CORE-006"
    layer = 5
    name = "fuse-recovery"
    required_permissions = frozenset({"fuse.manage"})

    def execute(self, ctx: OperatorContext) -> Any:
        from .base import FuseState

        fuse: FuseState = ctx.payload["fuse"]
        probe = ctx.payload.get("probe")  # 返回 True 表示试探成功
        state = fuse.state
        if state == "HALF_OPEN" and callable(probe) and probe():
            fuse.record_success()
        return {"state_before": state, "state_after": fuse.state}
