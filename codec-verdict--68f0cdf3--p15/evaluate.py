"""One message x one losslessly representable encoding is one evaluation case."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from model import DEFAULT_MODEL, FAMILIES, load, rows
from verdict import analyze

PRIORITY = ("utf-8", "cp1252", "iso8859-1", "cp1251", "koi8-r", "shift_jis", "euc_jp", "gbk")


def evaluate(split, path=DEFAULT_MODEL, order=3):
    profiles = load(path)
    for p in profiles:
        p.order = order
    by_enc = defaultdict(Counter)
    failures, reasons, unencodable = [], Counter(), Counter()
    for row in rows():
        if row["split"] != split:
            continue
        text = row["text"]
        for enc in FAMILIES[row["lang"]]:
            try:
                b = text.encode(enc)
            except UnicodeEncodeError:
                unencodable[enc] += 1
                continue
            if b.decode(enc) != text:
                unencodable[enc] += 1
                continue
            verdict = analyze(b, profiles)
            stat = by_enc[enc]
            stat["cases"] += 1
            baseline_enc = next(c for c in PRIORITY if strict(b, c) is not None)
            stat["strict_first_correct"] += b.decode(baseline_enc) == text
            groups = verdict["groups"]
            correct = bool(groups) and b.decode(groups[0]["encodings"][0]) == text
            stat["rank1_text_correct"] += bool(correct)
            status = verdict["status"]
            reasons[status + "/" + verdict["reason"]] += 1
            if status in ("equivalent", "decided", "signature"):
                stat["accepted"] += 1
                stat["accepted_correct"] += bool(correct)
                if status == "equivalent":
                    stat["alias_sets"] += 1
            if not correct or status == "review":
                failures.append({"lang": row["lang"], "encoding": enc, "original": row["original"],
                                 "source_text": text, "bytes": b.hex(), "status": status,
                                 "rank1_correct": correct, "reason": verdict["reason"],
                                 "first": groups[0] if groups else None})
    total = Counter()
    for stat in by_enc.values():
        total.update(stat)
    return dict(split=split, order=order, sources=sorted({r["source"] for r in rows() if r["split"] == split}),
                total=total, per_encoding=by_enc, incompatible=unencodable, decisions=reasons,
                errors_and_reviews=failures)


def strict(b, enc):
    try:
        return b.decode(enc)
    except UnicodeDecodeError:
        return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--split", choices=("dev", "test"), default="test")
    ap.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    ap.add_argument("--order", type=int, choices=(1, 2, 3), default=3)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = evaluate(args.split, args.model, args.order)
    print(json.dumps(report if args.json else {"total": report["total"], "decisions": report["decisions"]},
                     ensure_ascii=False, indent=2))
