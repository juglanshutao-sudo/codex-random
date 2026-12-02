"""Categorical adjudication with a smoothed Dawid–Skene model. Standard library only."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile


def read_rows(path, fields):
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != fields:
            raise ValueError(f"{path}: expected CSV header {','.join(fields)}")
        for row in reader:
            if None in row or any(not row[k] or not row[k].strip() for k in fields):
                raise ValueError(f"{path}:{reader.line_num}: expected {len(fields)} nonblank fields")
            yield tuple(row[k].strip() for k in fields)


def prepare(votes, anchors=(), classes=None):
    by_item = defaultdict(dict)
    for item, worker, label in votes:
        if worker in by_item[item]:
            raise ValueError(f"duplicate vote for {item!r} by {worker!r}")
        by_item[item][worker] = label
    if not by_item:
        raise ValueError("no votes supplied")
    fixed = {}
    for item, label in anchors:
        if item not in by_item or item in fixed:
            raise ValueError(f"unknown or repeated anchor item {item!r}")
        fixed[item] = label
    observed = set(fixed.values()).union(*(v.values() for v in by_item.values()))
    classes = sorted(observed) if classes is None else list(classes)
    if len(classes) < 2 or len(set(classes)) != len(classes) or not observed <= set(classes):
        raise ValueError("need at least two distinct classes containing every vote and anchor")
    return {"classes": classes, "votes": {i: dict(sorted(v.items())) for i, v in sorted(by_item.items())},
            "anchors": fixed, "history": []}


def probabilities(scores):
    peak = max(scores)
    weights = [math.exp(x - peak) for x in scores]
    total = sum(weights)
    return [x / total for x in weights], peak + math.log(total)


def fit(data, smoothing=1.0, limit=200, tolerance=1e-7):
    if not 1e-9 <= smoothing <= 1e6 or not 0 < tolerance < 1 or limit < 1:
        raise ValueError("need smoothing in [1e-9, 1e6], tolerance in (0, 1), positive iterations")
    classes, votes, anchors = (data[k] for k in ("classes", "votes", "anchors"))
    n = len(classes)
    workers = sorted({w for row in votes.values() for w in row})
    label_id = {label: idx for idx, label in enumerate(classes)}
    worker_id = {w: idx for idx, w in enumerate(workers)}
    items = list(votes)
    encoded = [[(worker_id[w], label_id[l]) for w, l in votes[i].items()] for i in items]
    fixed = {j: label_id[anchors[i]] for j, i in enumerate(items) if i in anchors}
    q = []
    for j, row in enumerate(encoded):
        counts = Counter(l for _, l in row)
        q.append([float(fixed[j] == k) if j in fixed else (counts[k] + 1) / (len(row) + n)
                  for k in range(n)])
    trace = []
    for _ in range(limit):
        totals = [smoothing] * n
        matrices = [[[smoothing] * n for _ in classes] for _ in workers]
        for row, weights in zip(encoded, q):
            for k, weight in enumerate(weights):
                totals[k] += weight
                for w, observed in row:
                    matrices[w][k][observed] += weight
        denom = sum(totals)
        prior = [x / denom for x in totals]
        for worker in matrices:
            for k, row in enumerate(worker):
                denom = sum(row)
                worker[k] = [x / denom for x in row]
        lp = [math.log(x) for x in prior]
        lm = [[[math.log(x) for x in row] for row in worker] for worker in matrices]
        objective = smoothing * (sum(lp) + sum(sum(row) for worker in lm for row in worker))
        delta = 0.0
        for j, row in enumerate(encoded):
            scores = [p + sum(lm[w][k][observed] for w, observed in row) for k, p in enumerate(lp)]
            if j in fixed:
                objective += scores[fixed[j]]
            else:
                weights, norm = probabilities(scores)
                objective += norm
                delta = max(delta, max(abs(a - b) for a, b in zip(q[j], weights)))
                q[j] = weights
        trace.append(objective)
        if delta <= tolerance:
            break
    return {"prior": prior, "confusion": dict(zip(workers, matrices)), "posterior": dict(zip(items, q)),
            "iterations": len(trace), "converged": delta <= tolerance, "max_delta": delta,
            "objective": trace, "settings": {"smoothing": smoothing, "limit": limit, "tolerance": tolerance}}


def components(data):
    votes = data["votes"]
    worker_items = defaultdict(list)
    for i, row in votes.items():
        for w in row:
            worker_items[w].append(i)
    result = []
    unseen = set(votes)
    for first in sorted(votes):
        if first not in unseen:
            continue
        workers, items, stack = set(), [], [first]
        unseen.remove(first)
        while stack:
            item = stack.pop()
            items.append(item)
            for w in votes[item]:
                if w in workers:
                    continue
                workers.add(w)
                for i in worker_items[w]:
                    if i in unseen:
                        unseen.remove(i)
                        stack.append(i)
        result.append({"first_item": first, "items": len(items), "workers": sorted(workers),
                       "anchor_counts": dict(Counter(data["anchors"][i] for i in items if i in data["anchors"]))})
    return result


def summary(data, model):
    worker_support = Counter(w for row in data["votes"].values() for w in row)
    return {"classes": data["classes"], "items": len(data["votes"]), "votes": sum(worker_support.values()),
            "worker_support": worker_support, "anchors": len(data["anchors"]), "components": components(data),
            "prevalence": dict(zip(data["classes"], model["prior"])), "iterations": model["iterations"],
            "converged": model["converged"], "max_posterior_change": model["max_delta"]}


def ranked(classes, weights):
    return sorted(range(len(classes)), key=lambda k: (-weights[k], k))


def review_rows(data, model):
    result = []
    for item, weights in model["posterior"].items():
        a, b = ranked(data["classes"], weights)[:2]
        result.append({"item": item, "decision": data["classes"][a], "runner_up": data["classes"][b],
                       "p_top": weights[a], "margin": weights[a] - weights[b], "votes": len(data["votes"][item]),
                       "state": "adjudicated" if item in data["anchors"] else "inferred"})
    return sorted(result, key=lambda row: (row["state"] == "adjudicated", row["margin"], row["item"]))


def explain(data, model, item):
    if item not in data["votes"]:
        raise ValueError(f"unknown item {item!r}")
    labels = data["classes"]
    votes = data["votes"][item]
    lg = [math.log(p) for p in model["prior"]]
    contributions = {}
    for w, vote in votes.items():
        col = labels.index(vote)
        contributions[w] = [math.log(row[col]) for row in model["confusion"][w]]
    scores = [p + sum(v[k] for v in contributions.values()) for k, p in enumerate(lg)]
    evidence, _ = probabilities(scores)
    a, b = ranked(labels, evidence)[:2]
    return {"item": item, "binding_label": data["anchors"].get(item), "votes": votes,
            "posterior": dict(zip(labels, model["posterior"][item])),
            "vote_only_posterior_under_fitted_parameters": dict(zip(labels, evidence)),
            "comparison": [labels[a], labels[b]], "prior_log_odds": lg[a] - lg[b],
            "worker_log_odds": {w: v[a] - v[b] for w, v in contributions.items()},
            "total_log_odds": scores[a] - scores[b], "near_tie": evidence[a] - evidence[b] <= 0.05}


@contextmanager
def new_file(path):
    """Publish one complete file, atomically refusing to replace an existing destination."""
    path = Path(path)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent,
                                     delete=False) as f:
        try:
            yield f
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(f.name, path)
        finally:
            os.unlink(f.name)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode()).hexdigest()


def save(path, data, model):
    payload = {"schema": 1, "data": data, "model": model}
    with new_file(path) as f:
        json.dump({"sha256": digest(payload), "payload": payload}, f, ensure_ascii=False, allow_nan=False,
                  separators=(",", ":"))
        f.write("\n")


def load(path):
    with open(path, encoding="utf-8") as f:
        envelope = json.load(f)
    if not isinstance(envelope, dict) or "payload" not in envelope or digest(envelope["payload"]) != envelope.get("sha256"):
        raise ValueError("snapshot checksum mismatch")
    payload = envelope["payload"]
    if payload.get("schema") != 1:
        raise ValueError("unsupported snapshot schema")
    return payload["data"], payload["model"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    train = actions.add_parser("fit", help="fit a new snapshot from categorical votes")
    train.add_argument("votes", help="CSV header item,worker,label")
    train.add_argument("out", help="new snapshot path")
    train.add_argument("--anchors", help="CSV header item,label")
    train.add_argument("--classes", nargs="+", help="ordered class vocabulary, including unobserved classes")
    train.add_argument("--smoothing", type=float, default=1.0, help="pseudocount per class and matrix cell")
    train.add_argument("--limit", type=int, default=200)
    train.add_argument("--tolerance", type=float, default=1e-7)
    specs = (("summary", "report overlap, counts, prevalence and convergence"),
             ("queue", "list uncertain unadjudicated items, smallest top-two margin first"),
             ("explain", "inspect evidence behind a decision"),
             ("worker", "inspect a worker's confusion matrix and sample support"),
             ("bind", "record a binding correction and refit into a new snapshot"),
             ("export", "write complete decisions and posterior distributions to a new CSV"),
             ("history", "show binding correction history"))
    for name, help_text in specs:
        cmd = actions.add_parser(name, help=help_text)
        cmd.add_argument("snapshot")
        if name == "queue":
            cmd.add_argument("--limit", type=int, default=12)
        if name in ("bind", "explain"):
            cmd.add_argument("item")
        if name == "worker":
            cmd.add_argument("worker")
        if name == "bind":
            cmd.add_argument("label")
            cmd.add_argument("--reason", required=True)
        if name in ("bind", "export"):
            cmd.add_argument("out", help="new output path")
    args = parser.parse_args(argv)
    if args.action == "fit":
        anchors = read_rows(args.anchors, ["item", "label"]) if args.anchors else ()
        data = prepare(read_rows(args.votes, ["item", "worker", "label"]), anchors, args.classes)
        model = fit(data, args.smoothing, args.limit, args.tolerance)
        save(args.out, data, model)
        return summary(data, model)
    data, model = load(args.snapshot)
    if args.action == "summary":
        return summary(data, model)
    if args.action == "history":
        return {"initial_anchors_and_current_overrides": data["anchors"], "corrections": data["history"]}
    if args.action == "queue":
        if args.limit < 0:
            raise ValueError("limit must be nonnegative")
        return [r for r in review_rows(data, model) if r["state"] == "inferred"][:args.limit]
    if args.action == "explain":
        return explain(data, model, args.item)
    if args.action == "worker":
        w = args.worker
        if w not in model["confusion"]:
            raise ValueError(f"unknown worker {w!r}")
        support = [i for i, row in data["votes"].items() if w in row]
        return {"worker": w, "classes": data["classes"], "items": len(support),
                "observed_counts": dict(Counter(data["votes"][i][w] for i in support)),
                "expected_true_counts": [sum(model["posterior"][i][k] for i in support) for k in range(len(data["classes"]))],
                "rows_true_columns_observed": model["confusion"][w]}
    if args.action == "bind":
        if args.item not in data["votes"] or args.label not in data["classes"] or not args.reason.strip():
            raise ValueError("need an existing item, a known label and a nonblank reason")
        old = data["anchors"].get(args.item)
        if old == args.label:
            raise ValueError("item already has that binding label")
        prior = model["posterior"][args.item]
        data["history"].append({"item": args.item, "previous_anchor": old, "previous_posterior": prior,
                                "label": args.label, "reason": args.reason.strip()})
        data["anchors"][args.item] = args.label
        model = fit(data, **model["settings"])
        save(args.out, data, model)
        return explain(data, model, args.item)
    rows = review_rows(data, model)
    with new_file(args.out) as f:
        fields = list(rows[0]) + ["p:" + c for c in data["classes"]]
        writer = csv.DictWriter(f, fields)
        writer.writeheader()
        for row in rows:
            weights = model["posterior"][row["item"]]
            writer.writerow(dict(row, **dict(zip(fields[len(row):], weights))))
    return {"items_exported": len(rows), "path": args.out}


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, csv.Error) as error:
        print(f"council: {error}", file=sys.stderr)
        sys.exit(2)
