"""Train and audit operating-state models offline."""
import argparse
from pathlib import Path
import sys

from calibration import calibrate
from engine import fit
from records import decode, digest, observations, save_model


def main():
    parser = argparse.ArgumentParser(description="隐态轨记 · 一维等间隔班次观测")
    sub = parser.add_subparsers(dest="operation", required=True)
    tr = sub.add_parser("train", help="从无标签读数学习模型")
    tr.add_argument("input", type=Path)
    tr.add_argument("model", type=Path)
    tr.add_argument("--states", type=int, default=3)
    tr.add_argument("--seed", type=int, default=17)
    tr.add_argument("--starts", type=int, default=3)
    tr.add_argument("--iterations", type=int, default=80)
    tr.add_argument("--min-sd", type=float, default=.05, help="标准差下限，单位同观测")
    de = sub.add_parser("decode", help="解码、导出区段并可选应用人工确认")
    de.add_argument("model", type=Path)
    de.add_argument("input", type=Path)
    de.add_argument("output", type=Path)
    de.add_argument("--threshold", type=float, default=.8)
    de.add_argument("--decisions", type=Path)
    de.add_argument("--reference", type=Path, help="独立参考班次得分文件")
    de.add_argument("--alpha", type=float, default=.1, help="整班分布警示的秩检验水平")
    ca = sub.add_parser("calibrate", help="从独立同条件班次建立对数密度参考分布")
    ca.add_argument("model", type=Path)
    ca.add_argument("input", type=Path)
    ca.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.operation == "train":
            series = observations(args.input)
            model, stats = fit([v for _,v in series.values()], args.states,args.seed,args.starts,args.iterations,args.min_sd)
            settings = {k:getattr(args,k) for k in ("states","seed","starts","iterations","min_sd")}
            settings["training_sha256"] = digest(args.input.read_bytes())
            save_model(args.model,model,stats,settings)
            for i, (mu, var) in enumerate(zip(model.mean, model.variance)):
                print(f"S{i}  均值 {mu:.4f}  标准差 {var**.5:.4f}  自转移 {model.transition[i,i]:.4f}")
        elif args.operation == "calibrate":
            ref = calibrate(args.model,args.input,args.output)
            print(f"{len(ref['shifts'])} 个独立参考班次已保存")
        else:
            summary = decode(args.model,args.input,args.output,args.threshold,args.decisions,args.reference,args.alpha)
            for row in summary["sequences"]:
                print(f"{row['sequence']}  {row['n']} 点  待查 {row['flagged']}  各状态采样数 {row['state_samples']}")
                if args.reference is not None:
                    p = row["rank_p"]
                    status = "无同长度参考" if p is None else f"秩 p={p:.4f}  分布警示 {row['distribution_alert']}"
                    print("  " + status)
    except (ValueError, OSError, TypeError, OverflowError) as exc:
        print(f"错误：{exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
