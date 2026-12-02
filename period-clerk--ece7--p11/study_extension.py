"""Score the frozen punctuation baselines and additive structural review channel."""
from collections import Counter
from pathlib import Path

from clerk import load_model
from core import active_candidates, candidate_weights, dump, evaluate, identity, probability, read_documents

ROOT = Path(__file__).resolve().parent


def compare(base, extended, docs):
    original = evaluate(base, docs)
    current = evaluate(extended, docs)
    assert base["weights"] == extended["weights"]
    for name in ("split_all", "space_upper"):
        assert original["overall"][name] == current["overall"][name]
    original_misses = {(r["id"], r["end"]) for r in original["errors"]
                       if r["gold"] and not r["candidate"]}
    covered = {}
    anchors = []
    per_document = []
    review_totals = Counter()
    for doc in docs:
        text = doc["text"]
        gold = set(doc["ends"])
        counts = Counter()
        for c in active_candidates(text, "structure"):
            counts["v3_queue"] += 1
            if "kind" not in c:
                counts["original_queue"] += 1
                continue
            e = c["end"]
            p = probability(candidate_weights(extended, c), c["features"])
            outcome = ("tp" if e in gold else "fp") if p >= .5 else ("fn" if e in gold else "tn")
            counts[outcome] += 1
            row = {"id": doc["id"], "end": e, "kind": c["kind"], "p": p, "gold": int(e in gold),
                   "outcome": outcome, "left": text[max(0,e-32):e], "right": text[e:e+32]}
            anchors.append(row)
            if (doc["id"], e) in original_misses:
                covered[doc["id"], e] = row
        review_totals.update(counts)
        per_document.append({"id": doc["id"], **counts})
    changes = []
    for (id_,e) in sorted(original_misses):
        anchor = covered.get((id_, e))
        changes.append({"id": id_, "end": e, "kind": anchor["kind"] if anchor else None,
                        "status": ("auto_recovered" if anchor["outcome"] == "tp" else "available_for_review")
                                  if anchor else "outside_queue"})
    return {"original": original["overall"], "expanded": current["overall"],
            "expanded_document_scores": current["documents"], "new_anchors": anchors,
            "original_missing_boundaries": changes, "workload": dict(review_totals),
            "per_document_workload": per_document, "errors_after": current["errors"]}


if __name__ == "__main__":
    train, old, fresh = [read_documents(ROOT / "data" / name) for name in
                         ("train.jsonl", "holdout.jsonl", "independent.jsonl")]
    seen_ids, seen_hashes = set(), set()
    for group in (train, old, fresh):
        for doc in group:
            key = identity(doc["text"])
            assert doc["id"] not in seen_ids and key not in seen_hashes
            seen_ids.add(doc["id"])
            seen_hashes.add(key)
    base = load_model(ROOT / "examples/model.json")
    ext = load_model(ROOT / "examples/model-v3.json")
    print(dump({"development_original_test": compare(base, ext, old),
                "independent_official_dev": compare(base, ext, fresh)}), end="")
