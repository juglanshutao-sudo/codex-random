"""独立重放：逐个候选直接代入，通过相邻点有限差分检查证书中的导数。"""
import json
from collections import deque

from format_io import FORMAT, checked_problem


def equal(actual, expected, context):
    # Python 的 False == 0。规范 JSON 比较保留整数、浮点数和布尔类型的区别。
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(f"证书不符：{context}")


def verify(cert):
    fields = {"format", "problem", "status", "seed_cursor", "seeds", "branches", "frontier", "families"}
    if type(cert) is not dict or set(cert) != fields or cert["format"] != FORMAT:
        raise ValueError("证书格式或字段不符")
    spec = checked_problem(cert["problem"])
    p, e = spec["prime"], spec["exponent"]
    terms = [(i,a) for i,a in enumerate(spec["coefficients"]) if a]

    def direct(x, modulus):
        return sum(a*pow(x, i, modulus) for i,a in terms) % modulus

    cursor = cert["seed_cursor"]
    if type(cursor) is not int or not 0 <= cursor <= p or type(cert["branches"]) is not list:
        raise ValueError("种子扫描位置或分支列表无效")
    seeds = [r for r in range(cursor) if direct(r, p) == 0]
    equal(cert["seeds"], seeds, "模 p 种子")
    if cursor < p and cert["branches"]:
        raise ValueError("种子尚未扫描完，已出现父根展开")

    # 与生成器的四元组状态独立：用 range 的未消费切片重建广度前沿。
    pending = deque()
    leaves = []
    def accept(level, residues):
        if level == e:
            leaves.append([residues.start, residues.step, len(residues)])
        else:
            pending.append((level, residues))

    for root in seeds:
        accept(1, range(root, root+1))
    for index, record in enumerate(cert["branches"]):
        if not pending:
            raise ValueError(f"分支 {index} 多余")
        level, group = pending.popleft()
        root = group[0]
        if len(group) > 1:
            pending.appendleft((level, group[1:]))
        m = p**level
        values = [direct(root+i*m, p*m) for i in range(p)]
        digits = [i for i, value in enumerate(values) if value == 0]
        q = values[0] // m
        d = ((values[1] - values[0]) % (p*m)) // m
        expected = {"level": level, "root": root, "q": q, "d": d}
        if not digits:
            expected["kind"] = "dead"
        elif len(digits) == 1:
            expected.update(kind="unique", digit=digits[0])
        elif len(digits) == p:
            expected["kind"] = "all"
        else:
            raise ValueError("直接枚举违反素数幂提升的分支数不变量")
        equal(record, expected, f"第 {index+1} 个分支，层 {level}，父根 {root}")
        if digits:
            first = root + digits[0]*m
            accept(level+1, range(first, first+len(digits)*m, m))
    frontier = [[k, group.start, group.step, len(group)] for k,group in pending]
    equal(cert["frontier"], frontier, "未处理前沿")
    equal(cert["families"], leaves, "已知目标层根族")
    expected_status = "complete" if cursor == p and not pending else "partial"
    equal(cert["status"], expected_status, "完成标志")
    return expected_status


if __name__ == "__main__":
    import argparse
    import sys
    from format_io import read_json

    parser = argparse.ArgumentParser(description="无需生成器即可独立核验 Lift Orchard 证书")
    parser.add_argument("certificate", help="证书 JSON")
    parser.add_argument("--problem", help="可选，以外部输入锁定原问题")
    args = parser.parse_args()
    try:
        cert = read_json(args.certificate)
        status = verify(cert)
        if args.problem:
            equal(cert["problem"], checked_problem(read_json(args.problem)), "外部输入绑定")
        print(f"验证通过 {status}")
    except (OSError, ValueError, RecursionError) as exc:
        print(f"验证失败：{exc}", file=sys.stderr)
        sys.exit(2)
