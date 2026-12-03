"""Period Braid command line."""
import argparse
import json
from pathlib import Path

from braid import audit, schedule
from study import run_study
from followup import paired, sensitivity


def main():
    parser = argparse.ArgumentParser(description="排程、逐次估计与可复现的交叉设计对照实验")
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("schedule", help="生成最小完整排程及转换矩阵")
    plan.add_argument("--treatments", type=int, choices=range(2, 33), default=4, metavar="2..32")
    plan.add_argument("--design", choices=["cyclic", "williams"], default="williams")
    study = sub.add_parser("study", help="运行两种设计的等人数配对实验")
    study.add_argument("--out", required=True, type=Path, help="一个新的输出目录")
    study.add_argument("--repeats", type=int, default=128)
    study.add_argument("--seed", type=int, default=1949)
    study.add_argument("--risks", type=float, nargs="+", default=[0., .2])
    compare = sub.add_parser("paired", help="在两种设计均可估的重复上比较误差")
    compare.add_argument("--estimates", type=Path, required=True, help="study 生成的 estimates.csv")
    compare.add_argument("--out", type=Path, required=True, help="新的输出目录")
    grid = sub.add_parser("sensitivity", help="枚举全部残留标签、直接对比与统一截期")
    grid.add_argument("--out", type=Path, required=True, help="新的输出目录")
    args = parser.parse_args()
    if args.command == "schedule":
        print(json.dumps(audit(schedule(args.treatments, args.design)), indent=2))
    else:
        try:
            if args.command == "paired":
                paired(args.estimates, args.out)
                report = "paired-summary.csv"
            elif args.command == "sensitivity":
                sensitivity(args.out)
                report = "prefix-summary.csv"
            else:
                run_study(args.out, args.repeats, args.risks, args.seed)
                report = "summary.csv"
        except (ValueError, OSError) as exc:
            parser.exit(2, f"{args.command}: {exc}\n")
        print(args.out/report)


if __name__ == "__main__":
    main()
