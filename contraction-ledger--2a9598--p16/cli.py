"""Contraction Ledger 命令行入口。"""
import argparse
import json
import sys
from pathlib import Path
from ledger import LedgerError, compare, optimize, verify


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise LedgerError(f"JSON 含重复字段 {key!r}")
        obj[key] = value
    return obj


def load(path):
    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=unique_keys)
    with Path(path).open(encoding="utf-8") as file:
        return json.load(file, object_pairs_hook=unique_keys)


def show(cert):
    print(f"表达式  {cert['expression']}")
    print("轴长度 ", "  ".join(f"{a}={n}" for a, n in cert["dimensions"].items()) or "标量")
    names = {"left": "从左到右", "greedy": "最少当步运算", "optimal": "全程最少乘加"}
    if "optimizer" in cert:
        search = cert["optimizer"]
        cap = search["max_intermediate"]
        print(f"精确搜索  中间上限 {cap if cap is not None else '不限'}"
              f"   最少乘加 {search['operations']}   非最终峰值 {search['peak_intermediate']}")
        print(f"二叉树  {search['tree']}   考察 {search['candidate_splits']} 个子集划分")
    for key in cert["paths"]:
        name = names[key]
        print(f"\n{name} ({key})")
        for s in cert["paths"][key]["steps"]:
            sources = " × ".join(f"{t['id']}[{t['axes'] or '标量'}]" for t in s["inputs"])
            retained = "  ".join(f"{a} 供 {','.join(users)}" for a, users in s["remaining_users"].items())
            print(f"  {sources} → {s['id']}   保留 {s['keep'] or '无'}   消去 {s['reduce'] or '无'}"
                  f"   shape={s['shape']}   元素 {s['elements']}   乘 {s['multiply']}   加 {s['add']}")
            if retained:
                print(f"     后续引用  {retained}")
        t = cert["paths"][key]["totals"]
        print(f"  合计   乘 {t['multiply']}   加 {t['add']}   中间峰值 {t['peak_intermediate']}"
              f"   最大步骤结果 {t['largest_result']}   活跃峰值 {t['peak_live']}")
    r = cert["result"]
    sample = r["values"] if len(r["values"]) <= 24 else r["values"][:24]
    tail = "" if len(r["values"]) <= 24 else f" …（共 {len(r['values'])} 项，--json 查看全部）"
    print(f"\n输出  {r['axes'] or '标量'}   shape={r['shape']}   {sample}{tail}")
    print(f"独立核对  {cert['oracle']['assignments']} 个全局指派，全部已执行路径与原式逐元素精确相等")


def main():
    parser = argparse.ArgumentParser(description="比较显式 Einstein 求和的两条收缩路径，重算精确值与成本。")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("compare", help="运行两条路径并与逐项求和核对")
    run.add_argument("input", help="输入 JSON 或 - 表示标准输入")
    run.add_argument("--json", action="store_true", help="输出完整 JSON 路径证书")
    exact = commands.add_parser("optimize", help="在中间元素上限内求二叉路径的全局最少乘加，最多 10 个操作数")
    exact.add_argument("input", help="输入 JSON 或 - 表示标准输入")
    exact.add_argument("--max-intermediate", type=int, metavar="N", help="限制单个非最终中间张量元素数")
    exact.add_argument("--json", action="store_true", help="输出带搜索条件和收缩树的完整证书")
    check = commands.add_parser("verify", help="由独立保留的原题重算整份证书")
    check.add_argument("input", help="原题 JSON 文件")
    check.add_argument("certificate", help="证书 JSON 文件")
    args = parser.parse_args()
    try:
        problem = load(args.input)
        if args.command == "verify":
            verify(problem, load(args.certificate))
            print("通过，输入指纹、结果与每一步成本均与重算一致。")
        else:
            cert = (optimize(problem, max_intermediate=args.max_intermediate)
                    if args.command == "optimize" else compare(problem))
            if args.json:
                print(json.dumps(cert, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                show(cert)
    except (OSError, ValueError) as error:
        print(f"输入错误：{error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
