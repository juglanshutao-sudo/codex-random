"""Static priority and replay diagnostics for axial.py."""
from engine import Grammar, InputError, checked_steps, fields, rewrite


def priority(grammar):
    """Each surviving rule has a three-module-or-shorter witness with bare word edges."""
    for rules in grammar.by_center.values():
        for offset, rule in enumerate(rules):
            blocker = next((prior for prior in rules[:offset]
                            if all(side not in prior or prior[side] == rule.get(side)
                                   for side in ("left", "right"))), None)
            left = rule.get("left", "")
            yield dict(rule=rule["id"], center=rule["from"],
                       blocked_by=blocker["id"] if blocker else None,
                       witness=None if blocker else left + rule["from"] + rule.get("right", ""),
                       at=None if blocker else len(left))


def lint_lines(grammar, steps):
    proofs = list(priority(grammar))
    lines = ["Global priority over all legal old words:"]
    for p in proofs:
        if p["blocked_by"]:
            lines.append(f"  unreachable {p['rule']}  earlier {p['blocked_by']} covers every matching context")
        else:
            lines.append(f"  can win     {p['rule']}  witness {p['witness']!r} at old offset {p['at']}")
    if not proofs:
        lines.append("  empty rule set")
    if steps is not None:
        counts = {p["rule"]: 0 for p in proofs}
        word = grammar.axiom
        for _ in range(checked_steps(steps)):
            step = rewrite(grammar, word)
            for winner, _, _ in step.rows:
                if winner is not None:
                    counts[winner] += 1
            word = step.new
        lines.append(f"Observed firings from supplied axiom over {steps} step(s):")
        lines.extend(f"  {rule}  {count}" for rule, count in counts.items())
    return lines


def divergence(expected, actual):
    """A canonical common-prefix/suffix hunk and all equivalent pure-indel starts."""
    start = 0
    while start < min(len(expected), len(actual)) and expected[start] == actual[start]:
        start += 1
    end, recorded_end = len(expected), len(actual)
    while end > start and recorded_end > start and expected[end-1] == actual[recorded_end-1]:
        end -= 1
        recorded_end -= 1
    earliest = start
    if end == start or recorded_end == start:
        larger = actual if end == start else expected
        size = abs(end - recorded_end)
        while earliest and larger[earliest - 1] == larger[earliest + size - 1]:
            earliest -= 1
    return earliest, start, end, recorded_end


def excerpt(label, word, start, end):
    lo, hi = max(0, start-8), min(len(word), end+8)
    if hi-lo <= 32:
        snippet = ascii(word[lo:hi])
    else:
        snippet = f"{ascii(word[lo:lo+16])} … {ascii(word[hi-16:hi])}"
    return f"  {label} [{start},{end})  len={len(word)}  context [{lo},{hi}) {snippet}"


def source_rows(step, earliest, start, end):
    # For a pure insertion, include adjacent emitters and any erased centers at the seam.
    # For repeated text take the union of equivalent alignments.
    seam = start == end
    for i, (winner, a, b) in enumerate(step.rows):
        if seam:
            relevant = a <= start and earliest <= b
        else:
            relevant = a < b and a < end and earliest < b
        if relevant:
            char = step.index.word[i]
            cause = winner or ("structure" if char in "[]" else "identity")
            yield f"    {char}@{i} via {cause} → [{a},{b})"


def mismatch(generation, expected, actual, step):
    earliest, start, end, recorded_end = divergence(expected, actual)
    lines = [f"replay mismatch at generation {generation}, first divergence offset {start}",
             excerpt("expected", expected, start, end), excerpt("recorded", actual, start, recorded_end)]
    if earliest != start:
        lines.append(f"  equivalent single-indel starts {earliest}..{start} inclusive (repeated symbols)")
    if step is None:
        lines.append("  source: supplied axiom (generation 0)")
    else:
        rows = list(source_rows(step, earliest, start, end))
        label = "expected insertion-seam neighbors / erased centers" if start == end else "expected emitters"
        lines.append(f"  G{generation-1} {label}, {len(rows)} source row(s):")
        lines.extend(rows[:6])
        if len(rows) > 6:
            lines.append(f"    … {len(rows)-6} more source rows")
        if not rows:
            lines.append("    empty old word")
    lines.append("  Source rows describe the expected derivation; the edit history is unknown.")
    return "\n".join(lines)


def verify_record(record, format_id):
    keys = {"format", "grammar", "steps", "words"}
    fields(record, keys, keys, "record")
    if record["format"] != format_id:
        raise InputError("unknown replay format")
    grammar = Grammar(record["grammar"])
    steps = checked_steps(record["steps"])
    stored = record["words"]
    if not isinstance(stored, list) or len(stored) != steps + 1:
        raise InputError("replay has an incorrect generation count")
    expected, step = grammar.axiom, None
    for n, found in enumerate(stored):
        if not isinstance(found, str):
            raise InputError(f"replay generation {n} must be a string")
        if expected != found:
            raise InputError(mismatch(n, expected, found, step))
        if n < steps:
            step = rewrite(grammar, expected)
            expected = step.new
    return grammar, stored


def lineage(grammar, words, generation, at, depth, limit):
    """Breadth-first, unique (generation, offset) expansion of positive derivation dependencies."""
    from bisect import bisect_right
    if not 0 <= generation < len(words):
        raise InputError(f"generation must be in 0..{len(words)-1}")
    if not 0 <= at < len(words[generation]):
        raise InputError(f"offset {at} outside generation {generation} of length {len(words[generation])}")
    if not 0 <= depth <= 32 or not 1 <= limit <= 128:
        raise InputError("depth must be 0..32 and limit must be 1..128")
    rules = {rule["id"]: rule for group in grammar.by_center.values() for rule in group}
    remaining = [at]
    nodes = []
    for distance in range(min(generation, depth) + 1):
        n = generation - distance
        step = rewrite(grammar, words[n-1]) if n and distance < depth else None
        following = {}
        for idx, offset in enumerate(remaining):
            if len(nodes) == limit:
                return dict(nodes=nodes, stop="node limit",
                            pending=len(remaining)-idx + len(following))
            item = dict(generation=n, offset=offset, symbol=words[n][offset])
            nodes.append(item)
            if step is None:
                item["kind"] = "axiom" if n == 0 else "depth boundary"
                continue
            owner = bisect_right(step.rows, offset, key=lambda row: row[2])
            winner, start, end = step.rows[owner]
            old = step.index.word
            item.update(kind="emission", rule=winner, span=[start,end], parents=[])
            role = "producer" if winner else "structure" if old[owner] in "[]" else "identity"
            edges = [(role, owner)]
            rule = rules.get(winner, {})
            if "left" in rule:
                edges.append(("left match", step.index.prev[owner]))
            if "right" in rule:
                edges.append(("right match", step.index.follow[owner+1]))
            for role, source in edges:
                item["parents"].append(dict(role=role, generation=n-1, offset=source, symbol=old[source]))
                following[source] = True
        remaining = list(following)
    return dict(nodes=nodes, stop="axiom" if depth >= generation else "depth limit", pending=0)


def lineage_lines(report):
    for item in report["nodes"]:
        ref = f"G{item['generation']} {item['symbol']}@{item['offset']}"
        if item["kind"] != "emission":
            yield f"{ref}  {item['kind']}"
            continue
        start, end = item["span"]
        yield f"{ref}  {item['rule'] or item['parents'][0]['role']}  emitted [{start},{end})"
        for parent in item["parents"]:
            yield f"    {parent['role']:<12} G{parent['generation']} {parent['symbol']}@{parent['offset']}"
    yield f"Stop: {report['stop']}; {len(report['nodes'])} unique locations shown"
    if report["pending"]:
        yield f"      {report['pending']} discovered locations remain unexpanded"
