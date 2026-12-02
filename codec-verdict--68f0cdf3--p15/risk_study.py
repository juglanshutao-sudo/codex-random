"""Stress the abstention policy using mixed copies of natural held-out messages."""
import json
from collections import Counter, defaultdict
from hashlib import sha256

from model import load, rows
from verdict import analyze


def text_prefix(text, encoding, budget):
    """Repeat a source message and stop only between encoded characters."""
    stream = (text + " ") * (budget + 1)
    used = 0
    for i, char in enumerate(stream):
        used += len(char.encode(encoding))
        if used > budget:
            return stream[:i]


def assess(report, data, correct_text, profiles):
    v = analyze(data, profiles)
    group = v["groups"][0] if v["groups"] else None
    correct = group is not None and data.decode(group["encodings"][0]) == correct_text
    report["cases"] += 1
    report["rank1_correct"] += correct
    for field in ("global_status", "status"):
        if v.get(field, v["status"]) != "review":
            report[field + "_accepted"] += 1
            report[field + "_accepted_wrong"] += not correct
    report["segment_conflict"] += any(r["kind"] == "segment_conflict" for r in v.get("risks", []))
    return v, correct


def main():
    profiles = load()
    by_length = defaultdict(Counter)
    by_pair = defaultdict(Counter)
    errors = []
    same_codec = Counter()
    held = [r for r in rows() if r["split"] == "test"]
    pairs = {"fr": ("utf-8", "cp1252"), "ru": ("cp1251", "koi8-r"),
             "ja": ("shift_jis", "euc_jp"), "zh_CN": ("gbk", "utf-8")}
    for lang, encodings in pairs.items():
        chosen = []
        for row in held:
            if row["lang"] != lang:
                continue
            try:
                encoded = [row["text"].encode(enc) for enc in encodings]
            except UnicodeEncodeError:
                continue
            if all(b.decode(enc) == row["text"] for b, enc in zip(encoded, encodings)):
                chosen.append(row)
            if len(chosen) == 6:
                break
        for row in chosen:
            for primary, secondary in (encodings, encodings[::-1]):
                whole = text_prefix(row["text"], primary, 120)
                for budget in (8, 16, 32, 64):
                    piece = text_prefix(row["text"], secondary, budget)
                    if piece.encode(primary) == piece.encode(secondary):
                        continue
                    for tail in (False, True):
                        b1, b2 = whole.encode(primary), piece.encode(secondary)
                        data, truth = (b1 + b2, whole + piece) if tail else (b2 + b1, piece + whole)
                        counts = Counter()
                        v, correct = assess(counts, data, truth, profiles)
                        by_length[budget].update(counts)
                        by_pair[primary + "/" + secondary].update(counts)
                        if not correct and v["status"] != "review" and len(errors) < 10:
                            errors.append(dict(source=row["source"], original=row["original"],
                                               primary=primary, secondary=secondary, tail=tail,
                                               budget=budget, sha256=sha256(data).hexdigest(),
                                               reason=v["reason"], top=v["groups"][0]))
    # Bilingual clean negatives: identical UTF-8 encoding across the language boundary.
    for idx in range(12):
        for a, b in (("fr", "ru"), ("ja", "zh_CN"), ("ru", "ja"), ("zh_CN", "fr")):
            left = [r["text"] for r in held if r["lang"] == a][idx]
            right = [r["text"] for r in held if r["lang"] == b][idx]
            truth = left + "\n" + right
            assess(same_codec, truth.encode(), truth, profiles)
    report = dict(source="gnupg2", clean_bilingual_utf8=same_codec,
                  mixed_by_minor_byte_budget=by_length, mixed_by_encoding=by_pair,
                  accepted_wrong_examples=errors)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
