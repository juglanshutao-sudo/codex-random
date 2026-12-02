"""钢琴短句指法 CLI。"""
import argparse
import json
import re
from pathlib import Path

import piano

ROOT = Path(__file__).resolve().parent
TRAIN = ROOT / "data/train.tsv"
TEST = ROOT / "data/holdout.tsv"
MODEL = ROOT / "data/model.json"


def load_model(path):
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    def count_row(row):
        return isinstance(row, list) and len(row) == 5 and all(type(c) is int and c >= 0 for c in row)
    if (not isinstance(obj, dict) or obj.get("format") != "piano-fingers/v1" or obj.get("backoff_mass") != 3
            or not isinstance(obj.get("counts"), dict) or not count_row(obj.get("finger_counts"))
            or "start" not in obj["counts"] or not all(count_row(row) for row in obj["counts"].values())):
        raise ValueError("模型格式或计数无效，请重新训练")
    return obj


def parse_pins(values):
    pins = {}
    for value in values:
        match = re.fullmatch(r"([1-9][0-9]*)=([1-5])", value)
        if not match:
            raise ValueError("钉点格式为 序号=指号，如 3=1")
        index, finger = map(int, match.groups())
        if index-1 in pins and pins[index-1] != finger:
            raise ValueError(f"第 {index} 音的指号互相冲突")
        pins[index-1] = finger
    return pins


def suggest(args):
    model = load_model(args.model)
    notes = piano.parse_notes(args.notes)
    pins = parse_pins(args.pin)
    out = piano.decode(model, notes, args.hand, pins)
    before = piano.decode(model, notes, args.hand, {})["fingers"] if pins else out["fingers"]
    out.update({"model_sha256": piano.fingerprint(args.model), "training_sha256": model.get("training_sha256"),
                "hand": args.hand, "notes_midi": notes, "pins_1based": {str(i+1): f for i,f in pins.items()},
                "unconstrained_fingers": before,
                "changed_positions_1based": [i for i,(a,b) in enumerate(zip(before,out["fingers"]),1) if a!=b]})
    if args.json:
        piano.write_json(out)
        return
    print(f"{'右' if args.hand=='R' else '左'}手 · 1 拇指 / 5 小指")
    print("序号  音高  建议指  模型边缘概率  修改")
    for i, (note, finger, probs) in enumerate(zip(notes, out["fingers"], out["marginals"])):
        flag = "已固定" if i in pins else (f"原为 {before[i]}" if before[i] != finger else "")
        print(f"{i+1:>4}  {note:>4}  {finger:>6}  {probs[finger-1]:>12.1%}  {flag}")
    print("概率来自本模型；钉点的 100% 表示人工约束。")


def protect_inputs(output, sources):
    if output is None:
        return
    for source in sources:
        if output.resolve() == source.resolve() or (output.exists() and source.exists() and output.samefile(source)):
            raise ValueError(f"输出与输入文件重合：{source}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    trainer = commands.add_parser("train", help="从已标注 TSV 重新训练")
    trainer.add_argument("--train", type=Path, default=TRAIN)
    trainer.add_argument("--output", type=Path, required=True)
    decoder = commands.add_parser("suggest", help="建议或校正单手乐句的指法")
    decoder.add_argument("--notes", required=True, help="以空格隔开，例如 'C4 D4 E4' 或 '60 62 64'")
    decoder.add_argument("--hand", choices=["R", "L"], default="R")
    decoder.add_argument("--pin", action="append", default=[], help="从 1 开始的序号=指号，可重复传入")
    decoder.add_argument("--model", type=Path, default=MODEL)
    decoder.add_argument("--json", action="store_true")
    evaluator = commands.add_parser("evaluate", help="审计拆分，重训并评估留出集")
    evaluator.add_argument("--train", type=Path, default=TRAIN)
    evaluator.add_argument("--test", type=Path, default=TEST)
    evaluator.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "suggest":
            suggest(args)
        elif args.action == "train":
            protect_inputs(args.output, [args.train])
            rows = piano.load_rows(args.train)
            model = piano.fit(rows)
            model["training_sha256"] = piano.fingerprint(args.train)
            piano.write_json(model, args.output)
        else:
            protect_inputs(args.output, [args.train, args.test])
            out = piano.evaluate(piano.load_rows(args.train), piano.load_rows(args.test))
            out.update({"training_sha256": piano.fingerprint(args.train), "test_sha256": piano.fingerprint(args.test)})
            piano.write_json(out, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
