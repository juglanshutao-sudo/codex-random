"""Teaching CLI for exact integer systems. Use -h for commands."""
import argparse
import json
from pathlib import Path
import sys

from smith import solve
from verify import read_json, replay, verify


def matrix_text(matrix):
    if not matrix:
        return "  []"
    return "\n".join("  [ " + "  ".join(map(str, row)) + " ]" for row in matrix)


def instruction(step):
    axis, kind, i, *args = step
    a = f"{axis}{i+1}"
    if kind == "neg":
        return f"{a} ← −{a}"
    b = f"{axis}{args[0]+1}"
    if kind == "swap":
        return f"{a} ↔ {b}"
    factor = args[1]
    sign = "+" if factor > 0 else "−"
    return f"{a} ← {a} {sign} {abs(factor)}·{b}"


def summary(problem, cert):
    m,n = cert["shape"]
    print(f"整数方程  ·  {m} 个方程 / {n} 个未知数")
    print("原矩阵 A\n" + matrix_text(problem["A"]))
    print(f"原右端 b = {problem['b']}")
    print("Smith 标准形 D = U A V\n" + matrix_text(cert["D"]))
    print("左换基 U\n" + matrix_text(cert["U"]))
    print("右换基 V\n" + matrix_text(cert["V"]))
    print(f"秩 = {cert['rank']}，变换后的方程为 D y = {cert['Ub']}，原变量 x = V y")
    result = cert["result"]
    if result["kind"] == "affine":
        print("整数特解 x₀ =",result["particular"])
        for j,vec in enumerate(result["basis"],1):
            print(f"  k{j} = {vec}")
        count = len(result["basis"])
        if count:
            terms = " + ".join(f"t{i}·k{i}" for i in range(1,count+1))
            print(f"全部解 x = x₀ + {terms}，每个 t 可独立取任意整数")
        else:
            print("整数解唯一。")
    else:
        w = result["w"]
        wa = [sum(t*r[j] for t,r in zip(w,problem["A"])) for j in range(n)]
        print(f"无整数解。见证 w = {w}，w A = {wa}，w b = {result['value']}。")
        s = result["modulus"]
        if s:
            print(f"w A 的每一项均为 {s} 的倍数，w b 除以 {s} 的余数为 {result['remainder']}。")
        else:
            print(f"对原方程加权求和将得到矛盾 0 = {result['value']}。")
    print(f"已核验 {len(cert['steps'])} 步换基。")


def check_step(which, steps):
    if which is not None and not 0 <= which <= len(steps):
        raise ValueError(f"步骤应在 0 到 {len(steps)} 之间")


def trace(problem, cert, which):
    n = cert["shape"][1]
    steps = cert["steps"]
    check_step(which,steps)
    if which in (None,0):
        print(f"\n第 0 步  ·  原方程\n{matrix_text(problem['A'])}\n右端 {problem['b']}")
    for i,state in enumerate(replay(problem["A"],problem["b"],n,steps),1):
        if which in (None,i):
            a,b,*_ = state
            print(f"\n第 {i} 步  ·  {instruction(steps[i-1])}\n{matrix_text(a)}\n右端 {b}")


def calculate(problem):
    if not isinstance(problem,dict) or not {"A","b"} <= problem.keys():
        raise ValueError("题目应为含 A 和 b 的 JSON 对象")
    if "columns" in problem and type(problem["columns"]) is not int:
        raise ValueError("columns 应为非负整数")
    cert = solve(problem["A"],problem["b"],problem.get("columns"))
    verify(problem,cert)
    return cert


def main(argv=None):
    parser = argparse.ArgumentParser(description="整数格换基账本：求解 A x = b，检查每次幺模变换")
    sub = parser.add_subparsers(dest="action",required=True)
    sub.add_parser("demo", help="演示一个解格和两类无解见证")
    p = sub.add_parser("solve", help="读取 JSON 题目，求解并自动核验证书")
    p.add_argument("problem",help="JSON 文件路径；- 表示标准输入")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--trace",action="store_true",help="逐步显示矩阵与右端项")
    group.add_argument("--step",type=int,help="显示指定步骤，0 表示原题")
    group.add_argument("--json",action="store_true",help="只输出机器可读证书")
    args = parser.parse_args(argv)
    try:
        if args.action == "demo":
            root = Path(__file__).resolve().parent / "examples"
            for num,(name,title) in enumerate((("family","一个自由参数"),("residue","余数障碍"),("dependency","零行矛盾")),1):
                print(f"\n演示 {num} / 3  ·  {title}")
                p = read_json(root/f"{name}.json")
                summary(p,calculate(p))
        else:
            p = read_json(args.problem)
            cert = calculate(p)
            check_step(args.step,cert["steps"])
            if args.json:
                print(json.dumps(cert,ensure_ascii=False,indent=2))
            else:
                summary(p,cert)
                if args.trace or args.step is not None:
                    trace(p,cert,args.step)
    except (OSError,ValueError) as exc:
        print(f"无法处理：{exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
