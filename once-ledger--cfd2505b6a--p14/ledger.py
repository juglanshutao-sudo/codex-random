"""只交一次 — 手写线性证明与有界证明合成。"""
import argparse
import sys
from files import read_problem, save_cert
from kernel import prove, tree_text
from search import Search
from syntax import LedgerError


def unwritten_receipt(path):
    if path:
        print(f"本次未生成证书，若目标已有文件则保留原件：{path}", file=sys.stderr)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="核验源程序中手写的 proof")
    solve = commands.add_parser("solve", help="从声明合成证明或守恒反证")
    for sub in (check, solve):
        sub.add_argument("source", help=".once 源文件")
        sub.add_argument("-o", "--out", metavar="CERT", help="保存可重验 JSON")
    solve.add_argument("--depth", type=int, default=7, help="递归规则深度，默认 7")
    solve.add_argument("--work", type=int, default=18000, help="子目标加分割候选的总预算")
    a = cli.parse_args()
    try:
        problem = read_problem(a.source)
        if a.command == "check":
            if not problem.proof:
                raise LedgerError("缺少手写 proof，自动合成请使用 solve")
            cert = prove(problem, problem.proof)
            status = "PROVED"
        else:
            if not 0 <= a.depth <= 64 or a.work < 1:
                raise LedgerError("depth 范围 0..64，work 至少为 1")
            search = Search(problem, a.depth, a.work)
            status, result = search.run()
            print(f"子目标 {search.visits} · 分割候选 {search.splits} · 深度界 {a.depth} · 工作界 {a.work}")
            if status == "UNKNOWN":
                print(f"UNKNOWN  {result}，尚无结论")
                unwritten_receipt(a.out)
                return 3
            cert = prove(problem, result) if status == "PROVED" else result
        if a.out:
            save_cert(a.out, cert, a.source)
        if status == "PROVED":
            print("PROVED ", cert["term"])
            print("\n".join(tree_text(cert["tree"])))
        elif cert["kind"] == "weighted-obstruction":
            formula = "，".join(f"{name}={weight}" for name, weight in cert["weights"].items())
            print(f"REFUTED  原子权重 {formula}。库存 {cert['stock_weight']}，目标 {cert['goal_weight']}")
            print("持久声明净权重 " + "，".join(f"{n}={w}" for n, w in cert["persistent_weights"].items()))
        else:
            print(f"REFUTED  原子 {cert['atom']} 的有符号权重必须守恒。库存 {cert['stock_weight']}，目标 {cert['goal_weight']}")
        return 0 if status == "PROVED" else 1
    except (ValueError, OSError, RecursionError) as exc:
        print("REJECTED", exc, file=sys.stderr)
        unwritten_receipt(a.out)
        return 2


if __name__ == "__main__":
    sys.exit(main())
