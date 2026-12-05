"""27 算子注册表。

算子语义清单以内核只读区登记册为准；本仓提供编号接入位与
统一执行契约（权限闸门 -> 熔断检查 -> execute -> 三层固化）。
真实语义逐个迁入时，继承 OperatorBase 覆写 execute() 并在
OPERATOR_SEMANTICS 中登记名称与说明。
"""
from __future__ import annotations

from typing import Dict, Type

from .base import OperatorBase
from .topology import OP_LAYER_ASSIGNMENT

# 语义登记：op_id -> {"name": ..., "desc": ...}
# 迁入真实语义前保持占位，避免编造。
OPERATOR_SEMANTICS: Dict[str, Dict[str, str]] = {}

_REGISTRY: Dict[str, Type[OperatorBase]] = {}


def _build_placeholder(op_id: str) -> Type[OperatorBase]:
    layer = OP_LAYER_ASSIGNMENT[op_id]

    class PlaceholderOperator(OperatorBase):
        pass

    PlaceholderOperator.op_id = op_id
    PlaceholderOperator.layer = layer
    PlaceholderOperator.name = OPERATOR_SEMANTICS.get(op_id, {}).get(
        "name", f"placeholder-{op_id}"
    )
    PlaceholderOperator.__doc__ = (
        f"{op_id} (L{layer}) 骨架接入位："
        "待内核登记册语义迁入后覆写 execute()。"
    )
    return PlaceholderOperator


def get_operator_class(op_id: str) -> Type[OperatorBase]:
    if op_id not in _REGISTRY:
        if op_id not in OP_LAYER_ASSIGNMENT:
            raise KeyError(f"unknown operator id: {op_id}")
        _REGISTRY[op_id] = _build_placeholder(op_id)
    return _REGISTRY[op_id]


def all_operator_ids() -> list:
    return sorted(OP_LAYER_ASSIGNMENT.keys())


def instantiate_all() -> Dict[str, OperatorBase]:
    return {op_id: get_operator_class(op_id)() for op_id in all_operator_ids()}
