"""Lacuna Type · 缺文补字台. Train, propose, review, and export UTF-8 text."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from model import Restorer, digest, fit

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


def propose(model_raw, text):
    scorer = Restorer(json.loads(model_raw))
    items = list(gaps(text))
    for item in items:
        item["candidates"] = scorer.rank(item["left"], item["right"], item["length"])
    return {"format": SESSION, "model_sha256": digest(model_raw), "manuscript": text,
            "manuscript_sha256": digest(text), "gaps": items}


def view(item):
    print(f"\n{item['id']:02}   {item['left']}〈{'□' * item['length']}〉{item['right']}")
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
    return corrected, {"model_sha256": session["model_sha256"], "source_sha256": digest(text),
                       "corrected_sha256": digest(corrected), "decisions": log}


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


def evaluate(data, cases):
    model = Restorer(data)
    training = set(data["training_line_hashes"])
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
        seen.add(whole)
        results = {}
        for label, unilateral in [("two_sided", False), ("left_only", True)]:
            choices = model.rank(left, right, len(gold), unilateral)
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
    p = commands.add_parser("edit", help="review a saved session, export corrected text and decisions")
    p.add_argument("session")
    p.add_argument("output", help="new directory")
    p.add_argument("--answers", help="replay a UTF-8 file, one rank, =manual text or ? per gap")
    p = commands.add_parser("evaluate", help="evaluate one explicitly masked gold span per held-out line")
    p.add_argument("model")
    p.add_argument("heldout", help="UTF-8 lines with ⟦gold⟧ annotations")
    p.add_argument("output", help="new JSON file with raw rankings and metrics")
    args = parser.parse_args()
    if args.command == "train":
        data = fit(read(args.corpus))
        new_file(args.model, formatted(data))
        print(f"Trained on {data['lines']} lines, {len(data['forward'][''])} characters in alphabet.")
    elif args.command == "suggest":
        session = propose(read(args.model), read(args.manuscript))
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
    else:
        result = evaluate(json.loads(read(args.model)), read(args.heldout))
        new_file(args.output, formatted(result))
        print(formatted(result["summary"]).strip())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, EOFError, KeyboardInterrupt) as exc:
        sys.exit(f"lacuna: {exc or 'review interrupted'}")
