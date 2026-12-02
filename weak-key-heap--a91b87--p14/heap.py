"""Finite stop-the-world collector. Public collect() expects a validated graph."""
from collections import defaultdict, deque


def collect(objects, roots, strong, weak, entries):
    def propagate(marks, seeds, epoch, links):
        """Store one deterministic first derivation for each new object."""
        pending = deque()
        fresh = []
        for obj, reason in seeds:
            if obj not in marks:
                marks[obj] = dict(reason, round=epoch)
                pending.append(obj)
                fresh.append(obj)
        while pending:
            owner = pending.popleft()
            for target, reason in links[owner]:
                if target not in marks:
                    marks[target] = dict(reason, round=epoch)
                    pending.append(target)
                    fresh.append(target)
        return sorted(fresh)

    roots_with_reason = [(obj, {"kind": "root"}) for obj in sorted(roots)]
    links = defaultdict(list)
    for owner, target in sorted(strong):
        links[owner].append((target, {"kind": "strong", "from": owner}))

    marks = {}
    rounds = [propagate(marks, roots_with_reason, 0, links)]
    single_wave = set(marks)
    while True:
        # Snapshot marks before activating any entry in this wave.
        seeds = [(value, {"kind": "entry", "table": table, "key": key})
                 for (table, key), value in sorted(entries.items())
                 if table in marks and key in marks and value not in marks]
        if not seeds:
            break
        rounds.append(propagate(marks, seeds, len(rounds), links))
        if len(rounds) == 2:
            single_wave = set(marks)

    live = set(marks)
    # A mutable one-pass collector can occasionally succeed by lucky input order.
    one_pass = {}
    propagate(one_pass, roots_with_reason, 0, links)
    for (table, key), value in entries.items():
        if table in one_pass and key in one_pass:
            propagate(one_pass, [(value, {"kind": "entry", "table": table, "key": key})], 1, links)

    # Ordinary strong table comparator: both entry endpoints retain from owner.
    for (table, key), value in sorted(entries.items()):
        links[table].append((key, {"kind": "strong-key", "table": table}))
        links[table].append((value, {"kind": "strong-value", "table": table, "key": key}))
    ordinary = {}
    propagate(ordinary, roots_with_reason, 0, links)
    extra = sorted(ordinary.keys() - live)
    return {
        "rounds": rounds, "witness": marks, "live": sorted(live), "dead": sorted(objects - live),
        "cleared_weak": [list(edge) for edge in sorted(weak) if edge[0] in live and edge[1] not in live],
        "removed_entries": [[table, key, value] for (table, key), value in sorted(entries.items())
                            if table in live and key not in live],
        "dead_incoming": {
            "strong": [list(edge) for edge in sorted(strong) if edge[1] not in live],
            "weak": [list(edge) for edge in sorted(weak) if edge[1] not in live],
        },
        "blocked_entries": [
            {"table": table, "key": key, "value": value,
             "missing": [role for role, obj in (("table", table), ("key", key)) if obj not in live]}
            for (table, key), value in sorted(entries.items()) if table not in live or key not in live
        ],
        "single_wave": {"missed": sorted(live - single_wave)},
        "one_pass": {"missed": sorted(live - one_pass.keys())},
        "strong_table": {"extra": extra, "extra_witness": {obj: ordinary[obj] for obj in extra}},
    }
