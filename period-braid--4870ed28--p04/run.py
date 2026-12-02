"""Period Braid command line."""
import argparse
import json
from pathlib import Path

from braid import audit, schedule
from study import run_study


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
    args = parser.parse_args()
    if args.command == "schedule":
        print(json.dumps(audit(schedule(args.treatments, args.design)), indent=2))
    else:
        try:
            run_study(args.out, args.repeats, args.risks, args.seed)
        except (ValueError, OSError) as exc:
            parser.exit(2, f"study: {exc}\n")
        print(args.out/"summary.csv")


if __name__ == "__main__":
    main()
