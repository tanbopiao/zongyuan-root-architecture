"""Merkle-DAG 锚定：SHA256 两两合并求根（规范第 7 章哈希锁底座）。"""
from __future__ import annotations

import hashlib
from typing import List


def _h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def merkle_root(leaves: List[str]) -> str:
    """输入叶子哈希（十六进制字符串），返回 Merkle 根。空表返回空串。"""
    if not leaves:
        return ""
    level = [leaf.lower() for leaf in leaves]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])  # 奇数层复制末位配对
        level = [_h(bytes.fromhex(level[i]) + bytes.fromhex(level[i + 1]))
                 for i in range(0, len(level), 2)]
    return level[0]


def leaf_hash(content: bytes) -> str:
    return _h(content)
