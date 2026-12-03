"""Post-review experiment: pair event-for-event while varying key names and tie rules."""
import csv
from collections import Counter
from itertools import permutations as bijections

from counters import MisraGries, SpaceSaving
from orders import ORDERS, arrange, permutations
from study import EXAMPLES, dump, read

METHODS = ("SpaceSaving/lexical", "SpaceSaving/oldest", "Misra-Gries")


def candidates(events, slots, threshold):
    """Exactly the 'possible' query, evaluated over the stored keys."""
    summaries = (SpaceSaving(slots), SpaceSaving(slots, "oldest"), MisraGries(slots))
    for event in events:
        for summary in summaries:
            summary.add(event)
    return [{k for k in s.values if s.bounds(k).high > threshold} for s in summaries]


def contrast(original, renamed, names, truth):
    inverse = {v: k for k, v in names.items()}
    normalized = {inverse[k] for k in renamed}
    old_tp, new_tp = len(original & truth), len(normalized & truth)
    old_fp, new_fp = len(original - truth), len(normalized - truth)
    return (int(normalized != original), int((old_tp, old_fp) != (new_tp, new_fp)),
            new_tp - old_tp, new_fp - old_fp)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def trace(events, names, slots, threshold):
    sequence = [names[k] for k in events]
    ss = SpaceSaving(slots)
    steps = []
    for pos, key in enumerate(sequence, 1):
        if key not in ss.values and len(ss.values) == slots:
            minimum = min(n for n, _ in ss.values.values())
            competing = sorted(k for k, (n, _) in ss.values.items() if n == minimum)
        else:
            minimum, competing = None, []
        victim = ss.add(key)
        if len(competing) > 1:
            steps.append(dict(position=pos, arrival=key, minimum=minimum,
                              tied=competing, evicted=victim))
    possible = sorted(k for k in ss.values if ss.bounds(k).high > threshold)
    truth = sorted(k for k, n in Counter(sequence).items() if n > threshold)
    return dict(replay=dict(events=sequence, slots=slots, threshold=threshold),
                renaming=names, lexical_ties=steps, truth=truth, possible=possible)


def run_naming(out):
    out.mkdir(parents=True, exist_ok=True)
    tiny, shoulder = (read(EXAMPLES / name) for name in ("tiny.json", "shoulder.json"))
    keys = sorted(tiny)
    maps = [dict(zip(keys, values)) for values in bijections(keys)]
    truth = {k for k, n in tiny.items() if n > 2}
    totals = Counter()
    affected_orders = Counter()
    count = 0
    for events in permutations(tiny):
        count += 1
        base = candidates(events, 2, 2)
        changed = set()
        for index, names in enumerate(maps):
            after = candidates((names[k] for k in events), 2, 2) if index else base
            for method, before, result in zip(METHODS, base, after):
                ids, metrics, _, _ = contrast(before, result, names, truth)
                totals[index, method, "identities"] += ids
                totals[index, method, "metrics"] += metrics
                if metrics:
                    changed.add(method)
        affected_orders.update(changed)
    rows = [dict(mapping="".join(names[k] for k in keys), method=m, orders=count,
                 changed_identities=totals[i, m, "identities"],
                 changed_metrics=totals[i, m, "metrics"])
            for i, names in enumerate(maps) for m in METHODS]
    write_csv(out / "names-tiny.csv", rows)

    tail_keys = sorted(k for k in shoulder if k.startswith("tail-"))
    assert len({shoulder[k] for k in tail_keys}) == 1
    tail_map = {k: k for k in shoulder}
    tail_map.update(zip(tail_keys, reversed(tail_keys)))
    threshold = 160
    truth = {k for k, n in shoulder.items() if n > threshold}
    large = []
    for order in ORDERS:
        for seed in range(40) if order.endswith("shuffle") else (0,):
            events = list(arrange(shoulder, order, seed))
            paired = [tail_map[k] for k in events]
            assert Counter(events) == Counter(paired)
            for slots in (4, 8, 16, 32):
                before = candidates(events, slots, threshold)
                after = candidates(paired, slots, threshold)
                for method, a, b in zip(METHODS, before, after):
                    ids, metrics, dtp, dfp = contrast(a, b, tail_map, truth)
                    large.append(dict(order=order, seed=seed, slots=slots, method=method,
                                      changed_identities=ids, changed_metrics=metrics,
                                      delta_tp=dtp, delta_fp=dfp))
    write_csv(out / "names-shoulder.csv", large)
    witness = {}
    for events, source_keys, target_keys, cutoff in (("AABCB", "ABC", "ZYX", 1),
                                                    ("AAAABBBDCC", "ABCD", "DCBA", 2)):
        witness[events] = [trace(events, dict(zip(source_keys, names)), 2, cutoff)
                           for names in (source_keys, target_keys)]
    dump(out / "names-witnesses.json", witness)
    summary = dict(
        tiny=dict(orders=count, maps=len(maps),
                  orders_with_any_metric_change={m: affected_orders[m] for m in METHODS},
                  reverse_mapping=[r for r in rows if r["mapping"] == "DCBA"]),
        shoulder={m: dict(pairs=sum(r["method"] == m for r in large),
                          changed_identities=sum(r["changed_identities"] for r in large if r["method"] == m),
                          changed_metrics=sum(r["changed_metrics"] for r in large if r["method"] == m))
                  for m in METHODS})
    dump(out / "names-results.json", summary)
    return summary
