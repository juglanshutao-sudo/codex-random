"""Generate auditable row-level results on the official writer-independent test set."""
import csv
import gzip
import io
import json
from pathlib import Path

import numpy as np

from model import CONDITIONS, SEEDS, encode, load_data, mask_points, review_ranks, top_two, train


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def writer_interval(deltas, writer_ids):
    unique = np.unique(writer_ids)
    # The same trace is reused in each seed. Keep writer and seed rows together.
    values = np.asarray(deltas)
    gains = np.array([values[:, writer_ids == w].sum() for w in unique])
    counts = np.array([values[:, writer_ids == w].size for w in unique])
    draw = np.random.default_rng(729).integers(0, len(unique), size=(2000, len(unique)))
    differences = 100 * gains[draw].sum(axis=1) / counts[draw].sum(axis=1)
    return {"mean_pp": float(100 * gains.sum() / counts.sum()),
            "interval_pp": np.quantile(differences, [0.025, 0.975]).tolist(),
            "writer_pp": {str(w): float(100 * g / n) for w, g, n in zip(unique, gains, counts)}}


def run(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    training, test = load_data()
    truth, people = test[:, 16], test[:, 17]
    selected = []
    summaries = []
    changes = {name: [] for name in CONDITIONS}
    raw = io.StringIO(newline="")
    rows = csv.writer(raw, lineterminator="\n")
    rows.writerow(["seed", "condition", "uci_test_row", "writer_local", "truth", "missing_indices",
                   "clean_pred", "clean_runnerup", "clean_margin", "clean_review_rank",
                   "aug_pred", "aug_runnerup", "aug_margin", "aug_review_rank"])
    for seed in SEEDS:
        clf = [train(training, seed, a) for a in (False, True)]
        for size, name in enumerate(CONDITIONS):
            rng = np.random.default_rng(np.random.SeedSequence([seed, size + 1]))
            observed = mask_points(test[:, :16].reshape(-1, 8, 2), size, rng)
            features = encode(observed)
            predictions = [top_two(c, features) for c in clf]
            labels = [p[0] for p in predictions]
            margins = [p[2] for p in predictions]
            ranks = [review_ranks(x) for x in margins]
            clean, aug = (c[:, 0] == truth for c in labels)
            diff = aug.astype(int) - clean.astype(int)
            changes[name].append(diff)
            summary = {"seed": seed, "condition": name, "n": len(truth),
                       "both_correct": int((clean & aug).sum()), "both_wrong": int((~clean & ~aug).sum()),
                       "clean_only": int((diff == -1).sum()), "aug_only": int((diff == 1).sum()), "review": []}
            for m, (model, right) in enumerate(zip(("clean", "aug"), (clean, aug))):
                for percent in (0, 10, 25):
                    limit = (len(truth) * percent) // 100
                    released = ranks[m] > limit
                    errors = int((released & ~right).sum())
                    summary["review"].append({"model": model, "budget_pct": percent, "reviewed": limit,
                                              "released": int(released.sum()), "release_errors": errors,
                                              "coverage": float(released.mean()),
                                              "release_error_rate": errors / int(released.sum())})
            summaries.append(summary)
            for i, y in enumerate(truth):
                missing = np.flatnonzero(np.isnan(observed[i, :, 0]))
                entry = [seed, name, i + 1, people[i], y, "|".join(str(pos) for pos in missing)]
                for k in range(2):
                    entry.extend([*labels[k][i], f"{margins[k][i]:.12f}", ranks[k][i]])
                rows.writerow(entry)
            if seed == SEEDS[0] and size == 1:
                groups = [("aug_harms", diff == -1), ("aug_repairs", diff == 1), ("both_wrong", ~clean & ~aug)]
                for kind, group in groups:
                    idx = np.flatnonzero(group)
                    if not len(idx):
                        continue
                    # First source row for discordant cases. Highest augmented margin for a shared mistake.
                    i = int(idx[np.argmax(margins[1][idx])] if kind == "both_wrong" else idx[0])
                    selected.append({"kind": kind, "seed": seed, "condition": name, "uci_test_row": i + 1,
                                     "writer_local": int(people[i]), "truth": int(truth[i]),
                                     "original": test[i, :16].reshape(8, 2).tolist(),
                                     "observed": [None if np.isnan(p[0]) else p.tolist() for p in observed[i]],
                                     "clean_pred": int(labels[0][i, 0]), "aug_pred": int(labels[1][i, 0]),
                                     "aug_margin": float(margins[1][i])})
    (out / "rows.csv.gz").write_bytes(gzip.compress(raw.getvalue().encode(), compresslevel=9, mtime=0))
    summary = {"seeds": list(SEEDS), "test_rows": len(test), "train_rows_before_duplication": len(training),
               "paired": summaries, "writer_bootstrap": {k: writer_interval(v, people) for k, v in changes.items()}}
    save_json(out / "summary.json", summary)
    save_json(out / "counterexamples.json", selected)
    return summary
