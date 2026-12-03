"""Stand-alone certificate checker. Intentionally imports no solver modules."""
import argparse
import json
import sys


def require(test, message):
    if not test:
        raise ValueError(message)


def check(doc):
    require(isinstance(doc, dict) and doc.get("format") == "privilege-ring/1", "文件格式错误")
    n, k = doc.get("n"), doc.get("k")
    require(type(n) is int and 2 <= n <= 32 and type(k) is int and 2 <= k <= 256, "n/K 超出范围")
    moves, frames, kind = doc.get("moves"), doc.get("frames"), doc.get("kind")
    require(kind in ("walk", "max-recovery", "illegal-cycle"), "未知轨迹类型")
    require(isinstance(moves, list) and isinstance(frames, list) and len(frames) == len(moves)+1,
            "步数与帧数不符")
    previous = None
    for t, row in enumerate(frames):
        require(isinstance(row, dict), f"第 {t} 帧须为对象")
        state = row.get("state")
        require(isinstance(state, list) and len(state) == n and
                all(type(x) is int and 0 <= x < k for x in state), f"第 {t} 帧计数器错误")
        # Guards derived as all linear discontinuities, plus the root's wrap-around equality.
        guards = [i + 1 for i, (a, b) in enumerate(zip(state, state[1:])) if a != b]
        if state[-1] == state[0]:
            guards.insert(0, 0)
        logged = row.get("enabled")
        require(isinstance(logged, list) and all(type(x) is int for x in logged) and logged == guards,
                f"第 {t} 帧使能集错误")
        require(type(row.get("tokens")) is int and row["tokens"] == len(guards) and
                row.get("legal") is (len(guards) == 1), f"第 {t} 帧令牌数或合法性错误")
        if previous is not None:
            node = moves[t-1]
            require(type(node) is int and node in prior_guards, f"第 {t} 步选了未使能节点")
            update = (previous[0] + 1) % k if node == 0 else previous[node-1]
            changed = [i for i in range(n) if previous[i] != state[i]]
            require(changed == [node] and state[node] == update, f"第 {t} 步改写值或改写位置错误")
        previous, prior_guards = state, guards
    if kind == "illegal-cycle":
        require(bool(moves) and frames[0]["state"] == frames[-1]["state"] and
                all(not row["legal"] for row in frames), "非法环须非空、闭合，且每一帧非法")
    if kind == "max-recovery":
        require(frames[-1]["legal"] and all(not row["legal"] for row in frames[:-1]),
                "恢复见证须恰在最后一帧首次合法")
        # The document claims a global upper bound. Verify this independently
        # by repeated elimination of states that still admit an illegal step.
        require(k ** n <= 32768, "最长恢复声明超过独立穷举上限 32768")
        from v0_probe import probe
        upper = probe(n, k)["worst"]
        require(upper is not None and len(moves) == upper,
                f"全局最坏步数为 {upper if upper is not None else '无有限上界'}，轨迹仅 {len(moves)} 步")
    return len(moves)


def print_tape(doc):
    print("步   执行    节点 0 → n−1 的计数器    可选节点    令牌   判定")
    for t, row in enumerate(doc["frames"]):
        move = "·" if t == 0 else str(doc["moves"][t-1])
        values = " ".join(map(str, row["state"]))
        active = ",".join(map(str, row["enabled"]))
        print(f"{t:>2}   {move:>3}    {values:<23} {active:<10} {row['tokens']:>2}    "
              + ("合法" if row["legal"] else "多令牌"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="用独立局部规则逐帧校验证书")
    parser.add_argument("file")
    args = parser.parse_args()
    try:
        with open(args.file, encoding="utf-8") as stream:
            document = json.load(stream)
        steps = check(document)
        print_tape(document)
        label = {"walk": "逐帧局部转移", "illegal-cycle": "可重复的非法闭环",
                 "max-recovery": "逐帧轨迹与全局最长界"}[document["kind"]]
        print(f"{label}核验通过，共 {steps} 步")
    except (ValueError, OSError) as err:
        print(f"回放失败 · {err}", file=sys.stderr)
        sys.exit(2)
