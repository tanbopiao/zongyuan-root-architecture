"""九原子指令链路闭环骨架（docs/07）：六环节＋心跳驱动＋指纹入口。

无关机语义：HeartbeatLoop 不设停止操作，run_rounds(n) 为观察窗口；
断电恢复语义由「固化基线＋指纹校验」承载：入口指纹不符即拒绝启动。
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import Any, Callable, Dict, List, Optional

CST = timezone(timedelta(hours=8))  # 体系标准时区
INDEX_PATTERN = re.compile(r"^ZY-Ω-\d{8}-\d{6}-\S+$")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass
class LoopState:
    """跨环节传递的状态包：上一环节输出即下一环节输入。"""

    entropy_hex: str = ""          # 元触发：环境熵值
    topology: Dict[str, Any] = field(default_factory=dict)
    bytecode: bytes = b""          # 元执行：抗退化字节码
    merkle_root: str = ""          # 元校验：动态默克尔根
    diff_pass: bool = False
    shards: List[bytes] = field(default_factory=list)  # 元存储：分片
    archive_index: str = ""        # 元存储：归档索引
    repaired: bool = False         # 元修复
    efficiency: float = 0.0        # 元迭代：熵减效率
    preload_params: Dict[str, Any] = field(default_factory=dict)


class YuanTrigger:
    """元触发：捕获环境熵值，映射拓扑坐标，注入扰动因子。"""

    name = "元触发"

    def process(self, state: LoopState, env: bytes) -> LoopState:
        state.entropy_hex = sha256_hex(env)
        state.topology = {
            "coord": state.entropy_hex[:16],
            "perturbation": int(state.entropy_hex[:8], 16) % 997,
        }
        return state


class YuanExecute:
    """元执行：并行多路微指令流，生成抗退化字节码。"""

    name = "元执行"

    def __init__(self, lanes: int = 3):
        self.lanes = lanes

    def process(self, state: LoopState, env: bytes) -> LoopState:
        # 多路微指令流：各路对熵值做不同轮次混淆后取一致长度
        streams = []
        for lane in range(self.lanes):
            data = env
            for _ in range(lane + 1):
                data = sha256_hex(data + bytes([lane])).encode()
            streams.append(data[:32])
        merged = bytes(a ^ b ^ c for a, b, c in zip(*streams))
        state.bytecode = merged
        state.topology["lanes"] = self.lanes  # 供元校验确定性重放
        return state


class YuanVerify:
    """元校验：确定性重放比对——同一熵值重算字节码必须一致。

    「动态默克尔森林三阶差分」的最小可运行实现：重放即校验，
    重放不一致视为退化超阈。基线随轮滚动（本轮输出即下轮基准）。
    """

    name = "元校验"

    def __init__(self, expected_root: Optional[str] = None):
        self.expected_root = expected_root

    def process(self, state: LoopState, env: bytes) -> LoopState:
        actual = sha256_hex(state.bytecode)
        # 确定性重放：按相同熵值与路数重算各路微指令流，应得到同一字节码
        lanes = state.topology.get("lanes", 3)
        streams = []
        for lane in range(lanes):
            data = env
            for _ in range(lane + 1):
                data = sha256_hex(data + bytes([lane])).encode()
            streams.append(data[:32])
        merged = bytes(a ^ b ^ c for a, b, c in zip(*streams))
        replay_root = sha256_hex(merged)
        state.merkle_root = actual
        state.diff_pass = (replay_root == actual)
        if not state.diff_pass:
            raise RuntimeError("merkle_diff_beyond_threshold")
        self.expected_root = actual  # 滚动基线：本轮输出即下轮校验基准
        return state


class YuanStore:
    """元存储：纠删码分片（k 数据片＋1 奇偶片），生成归档索引。"""

    name = "元存储"

    def __init__(self, k: int = 4):
        self.k = k

    def process(self, state: LoopState, env: bytes) -> LoopState:
        data = state.bytecode
        pad = (-len(data)) % self.k
        data += b"\x00" * pad
        size = len(data) // self.k
        shards = [data[i * size:(i + 1) * size] for i in range(self.k)]
        parity = bytes(a ^ b for a, b in
                       zip(shards[0], shards[1])) if self.k >= 2 else b""
        for s in shards[2:]:
            parity = bytes(a ^ b for a, b in zip(parity, s))
        shards.append(parity)
        state.shards = shards
        now = datetime.now(CST)
        suffix = state.entropy_hex[:6]
        state.archive_index = f"ZY-Ω-{now:%Y%m%d}-{now:%H%M%S}-{suffix}"
        if not INDEX_PATTERN.match(state.archive_index):
            raise RuntimeError("archive_index_format_invalid")
        return state


class YuanRepair:
    """元修复：三副本投票置换位翻转（热迁移修复的最小实现）。"""

    name = "元修复"

    def process(self, state: LoopState, env: bytes) -> LoopState:
        replicas = [bytes(state.bytecode), bytes(state.bytecode), bytes(state.bytecode)]
        # 注入单副本位翻转，验证多数派修复
        flipped = bytearray(replicas[0])
        flipped[0] ^= 0x01
        replicas[0] = bytes(flipped)
        votes: Dict[bytes, int] = {}
        for r in replicas:
            votes[r] = votes.get(r, 0) + 1
        repaired = max(votes, key=votes.get)
        state.repaired = (repaired != replicas[0])
        state.bytecode = repaired
        return state


class YuanIterate:
    """元迭代：提取熵减效率曲线，反向微调预加载参数。"""

    name = "元迭代"

    def process(self, state: LoopState, env: bytes) -> LoopState:
        # 熵减效率：字节码中不同字节占比（越接近均匀越高效）
        distinct = len(set(state.bytecode))
        state.efficiency = distinct / 256.0
        params = state.preload_params
        params["lanes"] = 3 if state.efficiency < 0.5 else 4
        params["last_index"] = state.archive_index
        return state


class HeartbeatLoop:
    """心跳驱动闭环：指纹入口校验＋六环节串行；无关机语义。"""

    def __init__(self, baseline_fingerprint: str):
        self.baseline_fingerprint = baseline_fingerprint
        self.stages = [YuanTrigger(), YuanExecute(), YuanVerify(),
                       YuanStore(), YuanRepair(), YuanIterate()]
        self.rounds_done = 0

    def verify_fingerprint(self, fingerprint: str) -> bool:
        return fingerprint == self.baseline_fingerprint

    def run_round(self, env: bytes) -> LoopState:
        state = LoopState()
        for stage in self.stages:
            state = stage.process(state, env)
        self.rounds_done += 1
        return state

    def run_rounds(self, n: int, env: bytes) -> List[LoopState]:
        return [self.run_round(env + i.to_bytes(4, "big")) for i in range(n)]
