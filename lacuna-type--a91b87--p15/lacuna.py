"""Lacuna Type · 缺文补字台. Train, propose, review, and export UTF-8 text."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from model import Restorer, digest, fit
import selective

GAP = re.compile(r"\[\[([1-8])\]\]")
BREAK = re.compile(r"[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]")
SESSION = "lacuna-type/session-v1"


def read(path):
    return Path(path).read_bytes().decode("utf-8")


def formatted(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n"


def new_file(path, content):
    path = Path(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        temp.write_bytes(content.encode("utf-8"))
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def gaps(text):
    matches = list(GAP.finditer(text))
    if not matches:
        raise ValueError("mark at least one gap with [[1]] through [[8]]")
    segments = []
    start = 0
    for match in matches:
        segments.append(text[start:match.start()])
        start = match.end()
    segments.append(text[start:])
    if any("[[" in part or "]]" in part for part in segments):
        raise ValueError("reserved double brackets must contain a gap length 1–8")
    for i, match in enumerate(matches):
        left = BREAK.split(segments[i])[-1]
        right = BREAK.split(segments[i+1])[0]
        yield {"id": i+1, "start": match.start(), "end": match.end(),
               "length": int(match[1]), "left": left[-28:], "right": right[:28]}


def propose(model_raw, text, policy=None):
    scorer = Restorer(json.loads(model_raw))
    if policy is not None:
        selective.validate(policy, digest(model_raw))
    items = list(gaps(text))
    for item in items:
        item["candidates"] = scorer.rank(item["left"], item["right"], item["length"])
        if policy is not None:
            signal = selective.evidence(scorer, item["left"], item["right"], item["candidates"])
            item["triage"] = selective.mark(signal, policy)
    session = {"format": SESSION, "model_sha256": digest(model_raw), "manuscript": text,
               "manuscript_sha256": digest(text), "gaps": items}
    if policy is not None:
        session["calibration_sha256"] = policy["calibration_sha256"]
        session["policy_sha256"] = digest(formatted(policy))
    return session


def view(item):
    print(f"\n{item['id']:02}   {item['left']}〈{'□' * item['length']}〉{item['right']}")
    if "triage" in item:
        t = item["triage"]
        label = "建议核取首选" if t["action"] == "suggest" else "请细查原稿"
        print(f"     {label} · {t['reason']} · 首二名每字分差 {t['margin_per_char']}")
        for name, direction in [("左", "left_seam"), ("右", "right_seam")]:
            seam = t[direction]
            if seam["count"]:
                print(f"     {name}邻文 {seam['context']!r} 与补文边字 {seam['edge']!r} 相接 {seam['count']} 次")
    print("     补文       Δlog     来源")
    for index, option in enumerate(item["candidates"], 1):
        text = json.dumps(option["text"], ensure_ascii=False)
        print(f" {index}   {text}    {option['delta_log']:7.2f}   {', '.join(option['source'])}")


def decide(answer, item):
    if answer == "?":
        return "unresolved", None
    if answer.startswith("="):
        term = answer[1:]
        if len(term) != item["length"] or BREAK.search(term):
            raise ValueError(f"manual fill must be {item['length']} code point(s) on one line")
        return "manual", term
    if answer in [str(i) for i in range(1, len(item["candidates"])+1)]:
        return "candidate", item["candidates"][int(answer)-1]["text"]
    raise ValueError("enter a displayed rank, =your text, or ? to retain the gap")


def review(session, answers=None):
    text = session["manuscript"]
    if session["format"] != SESSION or digest(text) != session["manuscript_sha256"]:
        raise ValueError("invalid session or altered manuscript")
    items = session["gaps"]
    originals = list(gaps(text))
    if len(items) != len(originals) or (answers is not None and len(answers) != len(items)):
        raise ValueError("expected exactly one decision and candidate list per gap")
    pieces, log = [], []
    last = 0
    for row, original in zip(items, originals):
        if any(row[k] != v for k, v in original.items()):
            raise ValueError("gap locations or context have changed")
        options = row["candidates"]
        if not 1 <= len(options) <= 5 or any(
                len(x["text"]) != row["length"] or BREAK.search(x["text"]) for x in options):
            raise ValueError("invalid session candidate")
        if answers is None:
            view(row)
            while True:
                answer = input("选序号，=手填，? 保留缺口 > ")
                try:
                    action, term = decide(answer, row)
                    break
                except ValueError as exc:
                    print(exc, file=sys.stderr)
        else:
            answer = answers[row["id"]-1]
            action, term = decide(answer, row)
        pieces.extend((text[last:row["start"]], text[row["start"]:row["end"]] if term is None else term))
        last = row["end"]
        log.append(dict(row, action=action, rank=int(answer) if action == "candidate" else None, fill=term))
    pieces.append(text[last:])
    corrected = "".join(pieces)
    record = {"model_sha256": session["model_sha256"], "source_sha256": digest(text),
              "corrected_sha256": digest(corrected), "decisions": log}
    for key in ("policy_sha256", "calibration_sha256"):
        if key in session:
            record[key] = session[key]
    return corrected, record


def edition(path, corrected, record):
    path = Path(path)
    if os.path.lexists(path):
        raise ValueError(f"choose a new output directory: {path}")
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        draft = Path(tmp) / "edition"
        draft.mkdir()
        (draft / "corrected.txt").write_bytes(corrected.encode("utf-8"))
        (draft / "decisions.json").write_bytes(formatted(record).encode("utf-8"))
        draft.rename(path)


def evaluate(data, cases, *, collect_signals=False, excluded_lines=()):
    model = Restorer(data)
    training = set(data["training_line_hashes"])
    excluded = set(excluded_lines)
    rows = []
    seen = set()
    for line in cases.splitlines():
        if not line.strip():
            continue
        if line.count("⟦") != 1 or line.count("⟧") != 1:
            raise ValueError("each evaluation line needs one ⟦gold⟧ mask")
        left, rest = line.split("⟦")
        gold, right = rest.split("⟧")
        whole = left + gold + right
        if digest(whole) in training or whole in seen:
            raise ValueError("duplicate held-out line or exact training overlap: " + whole)
        if digest(whole) in excluded:
            raise ValueError("evaluation line also used for calibration: " + whole)
        seen.add(whole)
        results = {}
        for label, unilateral in [("two_sided", False), ("left_only", True)]:
            choices = model.rank(left, right, len(gold), unilateral)
            if collect_signals and not unilateral:
                results["signal"] = selective.evidence(model, left, right, choices)
            terms = [x["text"] for x in choices]
            results[label] = {"top5": terms, "rank": terms.index(gold)+1 if gold in terms else None}
        rows.append(dict(left=left, gold=gold, right=right, length=len(gold),
                         unseen_char=any(c not in model.forward.table[""] for c in gold), **results))
    if not rows:
        raise ValueError("empty evaluation")
    summary = {}
    for key in ["two_sided", "left_only"]:
        ranks = [r[key]["rank"] for r in rows]
        summary[key] = dict(top1=ranks.count(1), top5=sum(x is not None for x in ranks),
                            cases=len(rows))
    return {"training_sha256": data["corpus_sha256"], "cases_sha256": digest(cases),
            "summary": summary, "cases": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    p = commands.add_parser("train", help="train on a UTF-8 file, one sample per line")
    p.add_argument("corpus")
    p.add_argument("model", help="new JSON file")
    p = commands.add_parser("suggest", help="display ranked proposals and save a review session")
    p.add_argument("model")
    p.add_argument("manuscript", help="UTF-8 text with explicit [[1]] … [[8]] holes")
    p.add_argument("session", help="new JSON file")
    p.add_argument("--policy", help="fitted policy JSON for editorial triage")
    p = commands.add_parser("edit", help="review a saved session, export corrected text and decisions")
    p.add_argument("session")
    p.add_argument("output", help="new directory")
    p.add_argument("--answers", help="replay a UTF-8 file, one rank, =manual text or ? per gap")
    p = commands.add_parser("evaluate", help="evaluate one explicitly masked gold span per held-out line")
    p.add_argument("model")
    p.add_argument("heldout", help="UTF-8 lines with ⟦gold⟧ annotations")
    p.add_argument("output", help="new JSON file with raw rankings and metrics")
    p.add_argument("--policy", help="report selective coverage on separate evaluation lines")
    p = commands.add_parser("calibrate", help="fit an editorial triage threshold on labeled development gaps")
    p.add_argument("model")
    p.add_argument("calibration", help="development lines with one ⟦gold⟧ each")
    p.add_argument("output", help="new JSON policy including calibration curve and raw evidence")
    p.add_argument("--target-accuracy", type=float, default=0.85)
    p.add_argument("--min-support", type=int, default=5)
    args = parser.parse_args()
    if args.command == "train":
        data = fit(read(args.corpus))
        new_file(args.model, formatted(data))
        print(f"Trained on {data['lines']} lines, {len(data['forward'][''])} characters in alphabet.")
    elif args.command == "suggest":
        policy = json.loads(read(args.policy)) if args.policy else None
        session = propose(read(args.model), read(args.manuscript), policy)
        new_file(args.session, formatted(session))
        for row in session["gaps"]:
            view(row)
    elif args.command == "edit":
        if os.path.lexists(args.output):
            raise ValueError("choose a new output directory")
        answers = read(args.answers).splitlines() if args.answers else None
        corrected, record = review(json.loads(read(args.session)), answers)
        edition(args.output, corrected, record)
        print(f"Exported {args.output}/corrected.txt and decisions.json")
    elif args.command == "calibrate":
        raw = read(args.model)
        dev = read(args.calibration)
        rows = evaluate(json.loads(raw), dev, collect_signals=True)["cases"]
        hashes = [digest(r["left"] + r["gold"] + r["right"]) for r in rows]
        policy = selective.calibrate(rows, digest(raw), digest(dev), hashes,
                                     args.target_accuracy, args.min_support)
        new_file(args.output, formatted(policy))
        print(formatted(policy["calibration_metrics"]).strip())
    else:
        raw = read(args.model)
        policy = json.loads(read(args.policy)) if args.policy else None
        excluded = ()
        if policy is not None:
            selective.validate(policy, digest(raw))
            excluded = policy["calibration_line_hashes"]
        result = evaluate(json.loads(raw), read(args.heldout), collect_signals=policy is not None,
                          excluded_lines=excluded)
        if policy is not None:
            for row in result["cases"]:
                row["triage"] = selective.mark(row["signal"], policy)
            result["summary"]["selective"] = selective.metrics(result["cases"], policy["threshold"])
            result["calibration_sha256"] = policy["calibration_sha256"]
            result["policy_sha256"] = digest(formatted(policy))
            result["model_sha256"] = digest(raw)
        new_file(args.output, formatted(result))
        print(formatted(result["summary"]).strip())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, EOFError, KeyboardInterrupt) as exc:
        sys.exit(f"lacuna: {exc or 'review interrupted'}")
