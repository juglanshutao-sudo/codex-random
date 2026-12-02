"""Paired out-of-vocabulary benchmark with multiple reference pronunciations."""
import random
from statistics import mean
from engine import decode, load


def distance(x, y):
    row = list(range(len(y) + 1))
    for i, a in enumerate(x, 1):
        nxt = [i]
        for j, b in enumerate(y, 1):
            nxt.append(min(nxt[-1]+1, row[j]+1, row[j-1]+(a != b)))
        row = nxt
    return row[-1]


def trial(model, word, refs, beam=24, top=3):
    result = decode(model, word, beam, top)
    candidates = result["candidates"]
    pred = tuple(candidates[0]["phones"]) if candidates else ()
    error, length, ref = min((distance(pred, r), len(r), r) for r in refs)
    return {"predicted": list(pred), "reference": list(ref), "edits": error, "length": length,
            "exact": bool(candidates) and pred in refs,
            "top_k_hit": any(tuple(c["phones"]) in refs for c in candidates),
            "unknown_letters": result["unknown_letters"], "other_mass": result["other_mass"],
            "p1": candidates[0]["probability"] if candidates else 0.,
            "proposals": [{"phones": c["phones"], "probability": c["probability"]} for c in candidates]}


def summary(records, key):
    rows = [r[key] for r in records]
    halves = sorted(records, key=lambda r: (r[key]["p1"], r["word"]))
    mid = len(rows)//2
    edits = sum(x["edits"] for x in rows)
    length = sum(x["length"] for x in rows)
    return {"words": len(rows), "edits": edits, "reference_phones": length, "per": edits/length,
            "word_accuracy": mean(x["exact"] for x in rows),
            "top_k_accuracy": mean(x["top_k_hit"] for x in rows),
            "unknown_words": sum(bool(x["unknown_letters"]) for x in rows),
            "mean_returned_mass": mean(1.-x["other_mass"] for x in rows),
            "confidence_halves": [{"n": len(part), "word_accuracy": mean(r[key]["exact"] for r in part),
                                   "mean_p1": mean(r[key]["p1"] for r in part)}
                                  for part in (halves[:mid], halves[mid:]) if part]}


def paired_interval(records):
    rng = random.Random(15031)
    rows = [(r["segment"]["edits"], r["segment"]["length"],
             r["single"]["edits"], r["single"]["length"]) for r in records]
    deltas = []
    for _ in range(2000):
        se, sl, be, bl = map(sum, zip(*rng.choices(rows, k=len(rows))))
        deltas.append(se/sl - be/bl)
    deltas.sort()
    return [deltas[49], deltas[1949]]


def evaluate(weights, heldout, beam=24, top=3):
    models = {}
    for label, blob in weights.items():
        overlap = set(heldout).intersection(blob["train_words"])
        if overlap:
            raise ValueError(f"heldout overlap with {label} training inputs: {sorted(overlap)[:4]}")
        models[label] = load(blob)
    records = []
    for word, refs in heldout.items():
        row = {"word": word, "references": [list(p) for p in refs]}
        for label, model in models.items():
            row[label] = trial(model, word, refs, beam, top)
        records.append(row)
    report = {k: summary(records, k) for k in models}
    report["decode"] = {"beam": beam, "top": top}
    if "single" in models:
        report["segment_minus_single_per"] = report["segment"]["per"] - report["single"]["per"]
        report["paired_percentile_95"] = paired_interval(records)
    return report, records
