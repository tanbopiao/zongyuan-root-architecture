#!/usr/bin/env python3
"""v0.3 扩展自测：九原子指令链路闭环。零依赖、零模型调用。"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from operators.loop import (  # noqa: E402
    INDEX_PATTERN, HeartbeatLoop, sha256_hex,
)

PASS = 0
FAIL = 0


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [PASS] {name}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} {detail}")


def test_fingerprint():
    print("[1] 指纹入口")
    fp = sha256_hex(b"baseline")
    loop = HeartbeatLoop(fp)
    check("正确指纹通过", loop.verify_fingerprint(fp))
    check("错误指纹拒绝", not loop.verify_fingerprint("deadbeef"))


def test_closed_loop():
    print("[2] 六环节闭环")
    loop = HeartbeatLoop(sha256_hex(b"baseline"))
    states = loop.run_rounds(3, b"env-entropy")
    check("三轮闭环全部完成", len(states) == 3 and loop.rounds_done == 3)
    s = states[0]
    check("元触发产出熵值与拓扑坐标", len(s.entropy_hex) == 64 and "coord" in s.topology)
    check("元执行产出字节码", len(s.bytecode) == 32)
    check("元校验通过", s.diff_pass and len(s.merkle_root) == 64)
    check("元存储分片齐全", len(s.shards) == 5 and len(set(s.shards)) == 5)
    check("归档索引格式合法", INDEX_PATTERN.match(s.archive_index) is not None,
          s.archive_index)
    check("元修复完成置换", s.repaired)
    check("元迭代产出效率与参数", 0 < s.efficiency <= 1 and "lanes" in s.preload_params)
    check("各轮索引互不相同",
          len({st.archive_index for st in states}) == 3)


def test_shard_recovery():
    print("[3] 分片重组")
    loop = HeartbeatLoop(sha256_hex(b"baseline"))
    s = loop.run_round(b"env-entropy")
    k = 4
    data = s.shards[0] + s.shards[1] + s.shards[2] + s.shards[3]
    parity = s.shards[4]
    # 丢任一数据片，用奇偶片恢复
    rebuilt = bytearray(k * len(s.shards[0]))
    lost_idx = 2
    acc = parity
    for i, sh in enumerate(s.shards[:k]):
        if i != lost_idx:
            acc = bytes(a ^ b for a, b in zip(acc, sh))
    shards2 = list(s.shards[:k])
    shards2[lost_idx] = acc
    rebuilt = b"".join(shards2)
    check("丢片后奇偶恢复一致", rebuilt == data)


def main():
    print("=== v0.3 扩展自测：九原子指令链路闭环 ===")
    test_fingerprint()
    test_closed_loop()
    test_shard_recovery()
    print(f"=== 结果：{PASS} pass / {FAIL} fail ===")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
