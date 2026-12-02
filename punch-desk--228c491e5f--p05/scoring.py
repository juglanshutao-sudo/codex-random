"""Ordered punch reconciliation for fixed-course individual events."""


def alignment_table(route, card):
    """Find canonical zero-based pairs, the optimum count, and suffix scores."""
    m, n = len(route), len(card)
    length = [[0] * (n + 1) for _ in range(m + 1)]
    ways = [[1] * (n + 1) for _ in range(m + 1)]
    for i in reversed(range(m)):
        for j in reversed(range(n)):
            diagonal = length[i + 1][j + 1]
            match = route[i] == card[j]
            best = max(length[i + 1][j], length[i][j + 1], diagonal + int(match))
            length[i][j] = best
            # Skip sets overlap precisely on alignments that skip both heads.
            count = 0
            if length[i + 1][j] == best:
                count += ways[i + 1][j]
            if length[i][j + 1] == best:
                count += ways[i][j + 1]
            if diagonal == best:
                count -= ways[i + 1][j + 1]
            if match and diagonal + 1 == best:
                count += ways[i + 1][j + 1]
            ways[i][j] = count

    pairs = []
    j = 0
    remaining = length[0][0]
    for i, code in enumerate(route):
        if remaining == 0:
            break
        for k in range(j, n):
            if code == card[k] and length[i + 1][k + 1] == remaining - 1:
                pairs.append((i, k))
                j, remaining = k + 1, remaining - 1
                break
    return pairs, ways[0][0], length


def align(route, card):
    pairs, count, _ = alignment_table(route, card)
    return pairs, count


def review_options(route, card, suffix=None):
    """Per control, identify every possible partner and omission at optimal length."""
    if suffix is None:
        _, _, suffix = alignment_table(route, card)
    target = suffix[0][0]
    prefix = [0] * (len(card) + 1)
    result = []
    for i, code in enumerate(route):
        partners = []
        next_row = [0]
        for j, punch in enumerate(card):
            if code == punch and prefix[j] + 1 + suffix[i + 1][j + 1] == target:
                partners.append(j)
            score = max(prefix[j + 1], next_row[j], prefix[j] + int(code == punch))
            next_row.append(score)
        # Join an optimal prefix and suffix on either side of this omitted control.
        can_skip = any(left + right == target for left, right in zip(prefix, suffix[i + 1]))
        result.append((partners, can_skip))
        prefix = next_row
    return result


def interval(a, b):
    return b - a if a is not None and b is not None and b >= a else None


def reconcile(runner, route, punches):
    codes = [p["code"] for p in punches]
    pairs, count, suffix = alignment_table(route, codes)
    alternatives = []
    if count > 1:
        for i, (partners, can_skip) in enumerate(review_options(route, codes, suffix)):
            if len(partners) + int(can_skip) > 1:
                alternatives.append(dict(sequence=i + 1, code=route[i], can_skip=can_skip,
                                         raw_positions=[punches[j]["position"] for j in partners],
                                         source_rows=[punches[j]["source_row"] for j in partners]))
    used = {j for _, j in pairs}
    chosen = dict(pairs)
    issues, controls = [], []
    start, finish = runner["start"], runner["finish"]
    previous = start
    for i, code in enumerate(route):
        punch = punches[chosen[i]] if i in chosen else None
        stamp = punch["time"] if punch else None
        state = "Missing" if punch is None else ("Untimed" if stamp is None else "OK")
        controls.append(dict(sequence=i + 1, code=code, state=state,
                             raw_position=punch["position"] if punch else None,
                             source_row=punch["source_row"] if punch else None,
                             time=stamp, elapsed_s=interval(start, stamp),
                             leg_s=interval(previous, stamp)))
        previous = stamp
    missing = [str(c["sequence"]) for c in controls if c["state"] == "Missing"]
    if missing:
        issues.append("Missing course positions " + ", ".join(missing))
    extras = [p for j, p in enumerate(punches) if j not in used]
    untimed = [str(p["position"]) for p in punches if p["time"] is None]
    if untimed:
        issues.append("Untimed raw positions " + ", ".join(untimed))
    if extras:
        issues.append("Additional raw positions " + ", ".join(str(p["position"]) for p in extras))
    if count > 1:
        issues.append(f"{count} optimal alignments")
    endpoints_missing = False
    for name, stamp in (("start", start), ("finish", finish)):
        if stamp is None:
            issues.append("Missing " + name + " time")
            endpoints_missing = True
    clock = [("start", start)] + [(f'raw {p["position"]}', p["time"]) for p in punches] + [("finish", finish)]
    known = [(name, stamp) for name, stamp in clock if stamp is not None]
    reversals = [(a,b) for (a,t),(b,u) in zip(known,known[1:]) if t > u]
    for a, b in reversals:
        issues.append(f"Clock reversal from {a} to {b}")
    if runner["reason"]:
        issues.append("Reclassified from " + runner["registered_course"] + " to " + runner["course"])
    if missing:
        status = "MissingPunch"
    elif endpoints_missing or reversals:
        status = "TimeReview"
    else:
        status = "OK"
    return {**runner, "status": status, "rank": None, "elapsed_s": interval(start,finish),
            "finish_leg_s": interval(previous,finish), "alignment_count": count, "alternatives": alternatives,
            "controls": controls, "extras": extras, "punches": punches, "issues": issues}


def rank_by_course(records):
    groups = {}
    for r in records:
        if r["status"] == "OK":
            groups.setdefault(r["course"], []).append(r)
    for group in groups.values():
        previous, rank = None, None
        for position, r in enumerate(sorted(group, key=lambda r: (r["elapsed_s"], r["bib"])), 1):
            if previous != r["elapsed_s"]:
                rank = position
            r["rank"] = rank
            previous = r["elapsed_s"]
