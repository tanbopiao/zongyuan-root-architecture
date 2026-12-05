#!/usr/bin/env python3
"""算子框架自测：注册 / 拓扑 / 熔断降级 / 端到端。零依赖、零模型调用。

通过标准：
  1. 27 算子全部注册且层分配正确；
  2. 十层拓扑排序无环、覆盖全部算子；
  3. 熔断器连续失败进入 OPEN，冷却后半开，成功后闭合；
  4. 权限闸门拒绝越权调用；
  5. 三层固化 fail-closed；
  6. 示例算子端到端返回 ok。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operators import (  # noqa: E402
    FuseState, OperatorBase, OperatorContext,
    LAYER_NAMES, all_operator_ids, get_operator_class,
    instantiate_all, topological_sort,
)

PASS = 0
FAIL = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} {detail}")


def test_registry() -> None:
    print("[1] 算子注册")
    ids = all_operator_ids()
    check("27 个算子全部注册", len(ids) == 27, f"got {len(ids)}")
    check("编号连续 OP-001..OP-027", ids[0] == "OP-001" and ids[-1] == "OP-027")
    ops = instantiate_all()
    check("全部可实例化", all(ops[i].layer >= 1 for i in ops))


def test_topology() -> None:
    print("[2] 十层拓扑")
    order = topological_sort()
    check("拓扑排序覆盖 27 节点", len(order) == 27)
    check("十层名称完整", len(LAYER_NAMES) == 10)


def test_fuse() -> None:
    print("[3] 熔断降级")
    fuse = FuseState(threshold=3, cooldown_s=0.05)
    states = [fuse.record_failure() for _ in range(3)]
    check("连续 3 次失败进入 OPEN", states[-1] == "OPEN")
    check("OPEN 期间状态为 OPEN", fuse.state == "OPEN")
    time.sleep(0.06)
    check("冷却后进入 HALF_OPEN", fuse.state == "HALF_OPEN")
    fuse.record_success()
    check("成功后闭合", fuse.state == "CLOSED")


def test_permissions() -> None:
    print("[4] 权限闸门")

    class Guarded(OperatorBase):
        op_id = "OP-T01"
        layer = 1
        name = "guarded"
        required_permissions = frozenset({"ledger.write"})

        def execute(self, ctx):
            return "ok"

    op = Guarded()
    denied = op.run(OperatorContext(permissions=frozenset()))
    check("越权调用被拒绝", denied.status == "error" and "permission_denied" in denied.error)
    allowed = op.run(OperatorContext(permissions=frozenset({"ledger.write"})))
    check("持权调用通过", allowed.status == "ok")


def test_solidify() -> None:
    print("[5] 三层固化")

    class BrokenLedger(OperatorBase):
        op_id = "OP-T02"
        layer = 2
        name = "broken-ledger"

        def persist_ledger(self, data):
            return False

        def execute(self, ctx):
            return "data"

    op = BrokenLedger()
    report = op.solidify({"x": 1})
    check("账本层失败即整体失败", report["ledger"] is False and not all(report.values()))


def test_end_to_end() -> None:
    print("[6] 端到端")
    op = get_operator_class("OP-001")()
    result = op.run(OperatorContext(permissions=frozenset(), payload={"ping": 1}))
    check("占位算子返回 error（execute 未实现）", result.status == "error")

    class Echo(OperatorBase):
        op_id = "OP-E2E"
        layer = 1
        name = "echo"

        def execute(self, ctx):
            return ctx.payload

    echo = Echo()
    echo.set_fallback(lambda ctx: {"fallback": True})
    ok = echo.run(OperatorContext(payload={"hello": "root"}))
    check("示例算子端到端 ok", ok.status == "ok" and ok.data == {"hello": "root"})


def main() -> int:
    print("=== 元枢全域自治内核 · 算子框架自测 ===")
    test_registry()
    test_topology()
    test_fuse()
    test_permissions()
    test_solidify()
    test_end_to_end()
    print(f"=== 结果：{PASS} pass / {FAIL} fail ===")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
