"""CLI for drift-watch. All experiment output is written to a new directory."""

import argparse
import csv
import json
import sys
from pathlib import Path

from detectors import Scores
from experiment import ALL, CAL, CHANGE, HOLD, METHODS, PRIMARY_SEED, measurements, study, magnitude_verdict

HERE = Path(__file__).resolve().parent


def positive(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("次数必须至少为 1")
    return value


def data_at(directory):
    return json.loads((directory / "summary.json").read_text(encoding="utf-8"))


def show(data):
    print(f"独立健康流的 180 点班次误报率，目标 5%（种子 {data['seed']}）")
    for method in METHODS:
        result = data["groups"][HOLD.key][method]
        print(f"{method:>6}  门限 {data['thresholds'][method]:.5f}  "
              f"{result['false_alarms']}/{result['n']} = {result['rate']:.2%}")
    print("\n工况            共同风险集   窗口减PH等待     配对近似95%区间       PH/窗口限期漏报")
    for key, g in data["groups"].items():
        if "common" not in g:
            continue
        c = g["common"]
        effect = c["window_minus_ph"]
        point = f"{effect:.2f}" if effect is not None else "无配对"
        ci = c["ci95"]
        ci_text = f"[{ci[0]:.2f}, {ci[1]:.2f}]" if ci else "样本不足"
        misses = [f"{g[m]['miss_rate']:.1%}" if g[m]['at_risk'] else "无风险集" for m in METHODS]
        print(f"{key:15} {c['n']:5}  {point:>10}  "
              f"{ci_text:>17}    {' / '.join(misses)}")
    ar = data["groups"]["ar_null"]
    print(f"AR(1) ρ=0.6 健康流沿用原门限，误报 PH {ar['ph']['rate']:.1%} / 窗口 {ar['window']['rate']:.1%}")
    print("预定主结论 ·", data["decision"])
    print("8 点幅度的独立区间判据 ·", magnitude_verdict(data["groups"]["step_050"]["common"], data["matched"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="读取已保存的正式运行结果")
    demo.add_argument("--results", type=Path, default=HERE / "evidence")
    run = sub.add_parser("study", help="使用独立随机流重新校准并运行全部试验")
    run.add_argument("--seed", type=int, default=PRIMARY_SEED)
    run.add_argument("--calibration", type=positive, default=3000)
    run.add_argument("--holdout", type=positive, default=3000)
    run.add_argument("--shift", type=positive, default=1500)
    run.add_argument("--out", type=Path, required=True)
    trace = sub.add_parser("trace", help="将某次实验的逐点读数、分数和报警导出至标准输出")
    trace.add_argument("group", choices=[key for key in ALL if key != CAL.key])
    trace.add_argument("trial", type=int)
    trace.add_argument("--results", type=Path, default=HERE / "evidence")
    args = parser.parse_args()
    if args.command == "study":
        args.out.mkdir(parents=True, exist_ok=False)
        with (args.out / "trials.csv").open("w", newline="", encoding="utf-8") as output:
            data = study(args.seed, args.calibration, args.holdout, args.shift, output)
        (args.out / "summary.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        show(data)
        return
    data = data_at(args.results)
    if args.command == "demo":
        show(data)
        return
    count = data["groups"][args.group]["ph"]["n"]
    if not 0 <= args.trial < count:
        parser.error(f"轨迹编号应在 0 到 {count - 1} 之间")
    case = ALL[args.group]
    detector = Scores()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["reading", "value", "in_event", "ph_score", "window_score", "ph_first", "window_first"])
    first = [False, False]
    for index, value in enumerate(measurements(data["seed"], case, args.trial), 1):
        scores = detector.update(value)
        event = bool(case.shift and CHANGE <= index < CHANGE + case.duration)
        alarms = ["", ""]
        if scores is not None:
            for i, method in enumerate(METHODS):
                if not first[i] and scores[i] > data["thresholds"][method]:
                    alarms[i] = 1
                    first[i] = True
        writer.writerow([index, value, int(event), *(scores or ("", "")), *alarms])


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"错误 · {exc}")
