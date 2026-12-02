"""Review margin policies on training data only, holding whole source groups apart."""
from collections import Counter, defaultdict
import math

from model import Router, features


def grouped_diagnostics(seed, meta, extra_margins):
    policy = meta["policy"]
    margins = sorted(set([policy["min_margin"], *extra_margins]))
    if any(not math.isfinite(m) or m < 0 for m in margins):
        raise ValueError("diagnostic margins must be finite and nonnegative")
    groups = defaultdict(list)
    label_counts = Counter()
    audit_only = []
    eligible = []
    for row in seed:
        if features(row["text"]):
            groups[row["group"]].append(row)
            label_counts[row["label"]] += 1
            eligible.append(row)
        else:
            audit_only.append(row["id"])
    # The fully trainable label set must remain available in each scored fold.
    scores = {m: {label: Counter() for label in sorted(label_counts)} for m in margins}
    skipped, fold_sizes = [], {}
    for group, held_out in sorted(groups.items()):
        fold = [r for r in eligible if r["group"] != group]
        absent = sorted(label_counts.keys() - {r["label"] for r in fold})
        if absent:
            skipped.append({"group":group, "documents":len(held_out), "missing_labels":absent})
            continue
        model = Router(fold)
        fold_sizes[group] = len(held_out)
        for row in held_out:
            for margin in margins:
                forecast = model.predict(row["text"], {**policy, "min_margin":margin})
                proposed = forecast["proposal"]
                counter = scores[margin][row["label"]]
                counter["evaluated"] += 1
                counter["proposed"] += proposed is not None
                counter["correct"] += proposed == row["label"]
    def summarize(counter):
        n, p, c = (counter[k] for k in ("evaluated", "proposed", "correct"))
        return {"evaluated":n, "proposed":p, "correct":c, "wrong_proposals":p-c, "abstained":n-p,
                "coverage":p/n if n else None, "accuracy_among_proposals":c/p if p else None}
    sweep = []
    for margin, classes in scores.items():
        totals = sum(classes.values(), Counter())
        sweep.append({"min_margin":margin, **summarize(totals),
                      "by_label":{label:summarize(c) for label,c in classes.items()}})
    return {"model_id":meta["model_id"], "training_digest":meta["training_digest"],
            "method":"leave_one_training_source_group_out", "active_policy":policy,
            "learnable_documents":len(eligible), "audit_only_ids":audit_only,
            "scored_groups":fold_sizes, "skipped_groups":skipped, "policies":sweep}
