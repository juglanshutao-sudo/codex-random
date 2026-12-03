"""Compile an editable melody into rehearsal materials."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from model import name, solve, validate


def load(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"重复字段 {key!r}。")
            obj[key] = value
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def serial(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description="四孔练习簿 · 制作纸卡与节拍试听")
    commands = parser.add_subparsers(dest="command", required=True)
    for action, desc in [("check", "查看完整移调证明"), ("build", "导出练习包到全新目录"),
                         ("practice", "按换指难度抽取和重复排练小节")]:
        cmd = commands.add_parser(action, help=desc)
        cmd.add_argument("source", type=Path)
        if action != "check":
            cmd.add_argument("output", type=Path)
        if action == "practice":
            cmd.add_argument("--bar", type=int, help="只选落在指定原谱小节的换指")
            cmd.add_argument("--repeat", type=int, default=3, help="连续练习的遍数（2–8）")
            cmd.add_argument("--tempo", type=int, help="独立练习的每分钟拍数（40–220）")
        cmd.add_argument("--shift", type=int, help="固定移调半音数，优先于谱面 shift")
    args = parser.parse_args()
    score = load(args.source)
    chart, events = validate(score)
    proof = solve(chart, events)
    legal = proof["legal_shifts"]
    if not legal:
        print(serial(proof), end="")
        return 2
    if args.shift is not None:
        shift, location = args.shift, "--shift"
    elif "shift" in score:
        shift, location = score["shift"], "$.shift"
    else:
        shift, location = min(legal, key=lambda v: (abs(v), v)), "automatic"
    valid = type(shift) is int and shift in legal
    selection = {"field": location, "value": shift, "valid": valid}
    if args.command == "check" or not valid:
        print(serial({**proof, "selection": selection}), end="")
        return 0 if valid else 1
    report = None
    if args.command == "practice":
        from practice import drill, focus_card
        score, report = drill(score, events, chart, shift, args.bar, args.repeat, args.tempo)
        chart, events = validate(score)
        proof = solve(chart, events)
    from engrave import cards
    from rehearsal import write_wav
    target = args.output
    if target.exists() or target.is_symlink():
        raise ValueError(f"目录 {target} 已存在。请给新版取一个新目录名。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as sandbox:
        bundle = Path(sandbox) / "bundle"
        bundle.mkdir()
        cards(bundle / "teacher.pdf", score, events, chart, shift, False)
        cards(bundle / "recall.pdf", score, events, chart, shift, True)
        write_wav(bundle / "rehearsal.wav", score, events, shift)
        (bundle / "source.json").write_text(serial({**score, "shift": shift}), encoding="utf-8")
        proof["chosen_shift"] = shift
        proof["mapping"] = {name(p): name(p+shift) for p in sorted(
            {e.pitch for e in events if e.pitch is not None})}
        (bundle / "proof.json").write_text(serial(proof), encoding="utf-8")
        if report is not None:
            focus_card(bundle / "focus.pdf", score, report)
            (bundle / "changes.json").write_text(serial(report),encoding="utf-8")
        bundle.rename(target)
    print(f"{target} · 移调 {shift:+d} 半音 · {len(score['bars'])} 小节 · {score['tempo']} BPM")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, ImportError) as exc:
        print(f"排练卡未生成：{exc}", file=sys.stderr)
        sys.exit(1)
