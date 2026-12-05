"""十层依赖拓扑：27 算子的层序骨架与无环校验。

层序为框架默认编排；正式层序以内核只读区登记册为准。
"""
from __future__ import annotations

from typing import Dict, List, Tuple

# 层定义（L1 算力 -> L10 终极裁决）
LAYER_NAMES: Dict[int, str] = {
    1: "硬件算力物质底层",
    2: "存续确权与真值域",
    3: "自治内核与算子层",
    4: "协议与中间件层",
    5: "业务载体层",
    6: "联邦协同层",
    7: "合规纵深层",
    8: "进化账本层",
    9: "验证与灰度层",
    10: "终极裁决层",
}

# 27 算子的层分配（骨架默认；语义清单以内核登记册为准）
OP_LAYER_ASSIGNMENT: Dict[str, int] = {}
_layer_sizes = [3, 3, 3, 3, 3, 3, 3, 2, 2, 2]  # 十层共 27
_op_index = 1
for _layer, _size in enumerate(_layer_sizes, start=1):
    for _ in range(_size):
        OP_LAYER_ASSIGNMENT[f"OP-{_op_index:03d}"] = _layer
        _op_index += 1
assert len(OP_LAYER_ASSIGNMENT) == 27, "operator count must be 27"

# 层间依赖：下层 -> 上层（数据/事件流向）
LAYER_EDGES: List[Tuple[int, int]] = [
    (1, 2), (2, 3), (3, 4), (4, 5),
    (5, 6), (6, 7), (7, 8), (8, 9), (9, 10),
    (1, 3), (2, 4),  # 跨层快捷通道
]


def topological_sort() -> List[str]:
    """按层序返回算子执行顺序；存在环时抛出 ValueError。"""
    indegree: Dict[str, int] = {op: 0 for op in OP_LAYER_ASSIGNMENT}
    adjacency: Dict[str, List[str]] = {op: [] for op in OP_LAYER_ASSIGNMENT}
    for low, high in LAYER_EDGES:
        for src in [o for o, l in OP_LAYER_ASSIGNMENT.items() if l == low]:
            for dst in [o for o, l in OP_LAYER_ASSIGNMENT.items() if l == high]:
                adjacency[src].append(dst)
                indegree[dst] += 1
    queue = sorted([op for op, d in indegree.items() if d == 0])
    order: List[str] = []
    while queue:
        node = queue.pop(0)
        order.append(node)
        for nxt in adjacency[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
                queue.sort()
    if len(order) != len(OP_LAYER_ASSIGNMENT):
        raise ValueError("dependency cycle detected in operator topology")
    return order
