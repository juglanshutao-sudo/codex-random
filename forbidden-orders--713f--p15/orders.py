"""有限阶经典排列模式工坊。内部下标从 0 开始，证书位置从 1 开始。"""
import argparse
import json
import sys
from functools import lru_cache
from itertools import combinations
from pathlib import Path

MAX_ENUM = 9
MAX_INSPECT = 12


def permutation(seq, allow_empty=True):
    if not isinstance(seq, (tuple, list)) or any(type(v) is not int for v in seq):
        raise ValueError("排列必须是整数数组")
    word = tuple(seq)
    if len(word) > MAX_INSPECT:
        raise ValueError(f"排列或模式最长为 {MAX_INSPECT}")
    if not word and not allow_empty:
        raise ValueError("禁止模式不能为空；空模式基请省略 --avoid")
    if sorted(word) != list(range(1, len(word) + 1)):
        raise ValueError("排列必须恰好包含 1 到长度的每个整数一次")
    return word


def basis_of(raw):
    if not isinstance(raw, (tuple, list)):
        raise ValueError("模式基必须是数组")
    return tuple(dict.fromkeys(permutation(p, allow_empty=False) for p in raw))


@lru_cache(maxsize=4096)
def relative_order(values):
    ranks = {value: i for i, value in enumerate(sorted(values), 1)}
    return tuple(ranks[v] for v in values)


@lru_cache(maxsize=128)
def positions(size, length):
    return tuple(combinations(range(size), length))


def record(word, basis, pattern=None, ix=()):
    witness = None if pattern is None else {
        "pattern": list(pattern),
        "positions": [j + 1 for j in ix],
        "values": [word[j] for j in ix],
    }
    return {"permutation": list(word), "basis": [list(p) for p in basis],
            "avoids": witness is None, "witness": witness}


def inspect_word(raw_word, raw_basis):
    word = permutation(raw_word)
    basis = basis_of(raw_basis)
    # 首个完成违例的前缀；同一前缀依照模式基顺序和位置字典序。
    for end in range(len(word)):
        for pattern in basis:
            for prefix in positions(end, len(pattern) - 1):
                ix = prefix + (end,)
                if relative_order(tuple(word[j] for j in ix)) == pattern:
                    return record(word, basis, pattern, ix)
    return record(word, basis)


def realizes(values, pattern):
    return all((values[a] < values[b]) == (pattern[a] < pattern[b])
               for a, b in combinations(range(len(pattern)), 2))


def verify(document):
    """核验包含见证，或独立穷举验证避免性断言。"""
    if not isinstance(document, dict):
        raise ValueError("证书必须是 JSON 对象")
    word = permutation(document.get("permutation"))
    basis = basis_of(document.get("basis"))
    if document.get("avoids") is True:
        if "witness" not in document or document["witness"] is not None:
            raise ValueError("避免性断言的 witness 必须为 null")
        for pattern in basis:
            for sub in combinations(word, len(pattern)):
                if realizes(sub, pattern):
                    raise ValueError("排列包含模式基中的模式，避免性断言不成立")
        return True
    w = document.get("witness")
    if document.get("avoids") is not False or not isinstance(w, dict):
        raise ValueError("包含证书必须给出违例位置，并标记 avoids=false")
    pattern = permutation(w.get("pattern"), allow_empty=False)
    if pattern not in basis:
        raise ValueError("证书所引模式不在模式基中")
    ix = w.get("positions")
    if (not isinstance(ix, list) or len(ix) != len(pattern)
            or any(type(i) is not int or not 1 <= i <= len(word) for i in ix)
            or any(a >= b for a, b in zip(ix, ix[1:]))):
        raise ValueError("证书位置必须一基、严格递增、位于排列内且与模式等长")
    values = [word[j - 1] for j in ix]
    claimed = w.get("values")
    if not isinstance(claimed, list) or any(type(v) is not int for v in claimed) or values != claimed:
        raise ValueError("证书数值与指定位点不符")
    if not realizes(values, pattern):
        raise ValueError("所选子序列的相对次序与模式不同")
    return True


def insertion_rules(basis):
    rules = {}
    for p in basis:
        peak = p.index(len(p))
        small = p[:peak] + p[peak + 1:]
        table = rules.setdefault(len(small), {})
        table.setdefault(small, []).append((peak, p))
    return rules


def forbidden_gaps(parent, rules):
    # gap 表示插入点之前有几个原元素；见 README 中的区间证明。
    n = len(parent)
    blocked = [None] * (n + 1)
    for size, patterns in rules.items():
        for ix in positions(n, size):
            shape = relative_order(tuple(parent[j] for j in ix))
            for peak, pattern in patterns.get(shape, ()):
                lo = ix[peak - 1] + 1 if peak else 0
                hi = ix[peak] if peak < size else n
                for gap in range(lo, hi + 1):
                    if blocked[gap] is None:
                        blocked[gap] = (pattern, ix, peak)
    return blocked


def enumerate_class(n, raw_basis, limit=10):
    if type(n) is not int or not 0 <= n <= MAX_ENUM:
        raise ValueError(f"枚举阶数须在 0 到 {MAX_ENUM} 之间")
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("许可排列输出数量须为非负整数或 all")
    basis = basis_of(raw_basis)
    rules = insertion_rules(basis)
    levels = [{"n": i, "attempted": 0, "accepted": 0, "rejected": 0} for i in range(n + 1)]
    levels[0].update(attempted=1, accepted=1)
    output = []
    first_rejection = None

    def visit(parent):
        nonlocal first_rejection
        size = len(parent)
        if size == n:
            if limit is None or len(output) < limit:
                output.append(list(parent))
            return
        stats = levels[size + 1]
        stats["attempted"] += size + 1
        for gap, hit in enumerate(forbidden_gaps(parent, rules)):
            if hit is not None:
                stats["rejected"] += 1
                if first_rejection is None:
                    p, ix, peak = hit
                    child = parent[:gap] + (size + 1,) + parent[gap:]
                    coords = ix[:peak] + (gap,) + tuple(j + 1 for j in ix[peak:])
                    first_rejection = {"parent": list(parent), "insert_after": gap,
                                       "certificate": record(child, basis, p, coords)}
                continue
            stats["accepted"] += 1
            visit(parent[:gap] + (size + 1,) + parent[gap:])

    visit(())
    return {"basis": [list(p) for p in basis], "levels": levels,
            "permutations": output, "omitted": levels[-1]["accepted"] - len(output),
            "first_pruned_in_traversal": first_rejection}


def parse_word(value):
    try:
        if value.strip().startswith("["):
            return permutation(json.loads(value))
        return permutation(tuple(int(token) for token in value.split(",")))
    except (ValueError, TypeError) as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_limit(value):
    if value == "all":
        return None
    try:
        n = int(value)
        if n >= 0:
            return n
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("请输入非负整数或 all")


def main():
    cli = argparse.ArgumentParser(description="禁模式排列工坊 • 有限阶枚举和一基证书")
    sub = cli.add_subparsers(dest="action", required=True)
    gen = sub.add_parser("enumerate", help="逐阶计数并列出目标阶许可排列")
    gen.add_argument("n", type=int)
    gen.add_argument("--limit", type=parse_limit, default=10, help="列出前几项，或 all（默认 10）")
    ins = sub.add_parser("inspect", help="查找最早出现违例的前缀")
    ins.add_argument("permutation", type=parse_word, help="逗号序列或 JSON 数组，如 3,1,4,2")
    for parser in (gen, ins):
        parser.add_argument("--avoid", type=parse_word, action="append", default=[],
                            help="一个禁止模式，如 2,3,1，可重复；省略代表空基")
    ver = sub.add_parser("verify", help="独立验证包含证书或避免性断言")
    ver.add_argument("file", help="inspect 输出的 JSON 文件；- 读取标准输入")
    sub.add_parser("demo", help="演示枚举、非连续违例和证书复核")
    args = cli.parse_args()
    try:
        if args.action == "enumerate":
            result = enumerate_class(args.n, args.avoid, args.limit)
        elif args.action == "inspect":
            result = inspect_word(args.permutation, args.avoid)
        elif args.action == "verify":
            payload = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            result = {"verified": verify(json.loads(payload))}
        else:
            basis = [(2, 3, 1)]
            evidence = inspect_word((3, 1, 4, 2), basis)
            result = {"enumeration": enumerate_class(4, basis, 4),
                      "inspection": evidence, "verified": verify(evidence)}
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError) as error:
        cli.exit(2, f"输入错误：{error}\n")
    except BrokenPipeError:
        return


if __name__ == "__main__":
    main()
