"""Wine classroom command-line notebook. Commands have help in Chinese."""
import argparse
import json
import sys
from pathlib import Path

from boundary import FEATURES, MARGIN, Model, alternative, load_json, named, raw_input, save_json


def parse_movable(allow, freeze):
    if allow == "none" or freeze == "all":
        return []
    if (allow is None and freeze is None) or allow == "all" or freeze == "none":
        return list(range(len(FEATURES)))
    selected = [s.strip() for s in (allow if allow is not None else freeze).split(",")]
    if len(set(selected)) != len(selected) or set(selected) - set(FEATURES):
        raise ValueError("列名未知或重复；运行 features 获取有效名称")
    return [i for i, name in enumerate(FEATURES) if (name in selected) == (allow is not None)]


def row_or_json(cmd):
    group = cmd.add_mutually_exclusive_group(required=True)
    group.add_argument("--row", type=int, help="Wine 原始数据行号，1 至 178")
    group.add_argument("--sample", type=Path, help="13 列原始量纲测量值 JSON 对象")


def main():
    parser = argparse.ArgumentParser(description="酒样分类边界簿 · Wine 三类线性模型")
    cmds = parser.add_subparsers(dest="cmd", required=True)
    cmds.add_parser("features", help="列出 13 个特征键")
    train = cmds.add_parser("train", help="用离线 Wine 数据训练并保存模型")
    train.add_argument("--model", required=True, type=Path)
    for cmd in ("predict", "audit"):
        sub = cmds.add_parser(cmd, help={"predict": "重载模型，预测样本",
                                        "audit": "审阅替代类、距离及重预测证据"}[cmd])
        sub.add_argument("--model", required=True, type=Path)
        row_or_json(sub)
        sub.add_argument("--out", type=Path, help="另存完整 JSON 报告")
        if cmd == "audit":
            sub.add_argument("--target", type=int, choices=[1, 2, 3], help="默认审阅两个替代类")
            mutable = sub.add_mutually_exclusive_group()
            mutable.add_argument("--allow", help="逗号分列；all 或 none")
            mutable.add_argument("--freeze", help="逗号分列；all 或 none")
    args = parser.parse_args()
    if args.cmd == "features":
        print("\n".join(FEATURES))
        return
    if args.cmd == "train":
        from wine_data import fit
        state, metrics = fit()
        save_json(args.model, state)
        print(json.dumps(metrics, indent=2))
        return
    if args.out and (args.out.resolve() == args.model.resolve() or
                     (args.sample and args.out.resolve() == args.sample.resolve())):
        raise ValueError("报告文件与输入文件重名")
    model = Model(load_json(args.model))
    if args.row is not None:
        from wine_data import data
        x, y = data()
        if not 1 <= args.row <= len(x):
            raise ValueError(f"样本行号应在 1 至 {len(x)} 内")
        raw = x[args.row - 1]
        origin = dict(row=args.row, observed_label=int(y[args.row - 1]))
    else:
        raw = raw_input(load_json(args.sample))
        origin = dict(sample=args.sample.name)
    pred = model.predict(raw)
    report = dict(origin=origin, sample=named(raw), prediction=pred, scores=model.scores(raw).tolist())
    if args.cmd == "audit":
        indices = parse_movable(args.allow, args.freeze)
        targets = [args.target] if args.target is not None else [k for k in [1, 2, 3] if k != pred]
        report.update(movable=[FEATURES[i] for i in indices], required_score_lead=MARGIN,
                      scope="model_only_unbounded_continuous_features",
                      alternatives=[alternative(model, raw, t, indices) for t in targets])
    if args.out:
        save_json(args.out, report)
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ArithmeticError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        sys.exit(2)
