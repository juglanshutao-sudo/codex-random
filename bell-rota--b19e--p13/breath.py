"""Find the shortest uniform delay of a suffix that makes an entire score playable."""
from rota import parse, solve


def shifted(data, at_ms, delay):
    """Produce a new score with original order, pins, durations and bell identities."""
    if delay == 0:
        return data
    return {**data, "notes": [
        {**note, "at_ms": note["at_ms"] + delay} if note["at_ms"] >= at_ms else note
        for note in data["notes"]
    ]}


def find_breath(data, at_ms, budget):
    score = parse(data)
    if at_ms is not None and all(note.at != at_ms for note in score.notes):
        raise ValueError("--at-ms must identify an existing chord onset")
    original = solve(score, budget)
    if original["status"] == "undetermined":
        return {"status":"undetermined", "probe_delay_ms":0, "search":original}
    if original["status"] == "feasible":
        return {"status":"already_feasible", "at_ms":at_ms, "minimum_delay_ms":0,
                "changes":original["changes"], "probes":1}

    cut = original["certificate"]["at_ms"] if at_ms is None else at_ms
    prefix_ends = [note.end for note in score.notes if note.at < cut]
    saturation = 0
    if prefix_ends:
        saturation = max(0, max(prefix_ends) + max(h.change for h in score.hands) - cut)
    latest_exportable = 10**12 - score.notes[-1].at
    upper = min(saturation, latest_exportable)
    common = {"at_ms":cut, "original_failure":original["certificate"], "saturation_ms":saturation}
    lower = 0
    short = original
    probes = 1

    def probe(delay):
        nonlocal probes
        probes += 1
        return solve(parse(shifted(data, cut, delay)), budget)

    def unknown(delay, report):
        return {**common, "status":"undetermined", "probe_delay_ms":delay,
                "probes":probes, "search":report}

    best = probe(upper) if upper else original
    if best["status"] == "undetermined":
        return unknown(upper, best)
    if best["status"] == "impossible":
        if upper < saturation:
            return {**common, "status":"timestamp_limit", "maximum_exportable_delay_ms":upper,
                    "probes":probes, "at_limit":best["certificate"]}
        return {**common, "status":"unrepairable", "probes":probes,
                "at_saturation":best["certificate"]}

    while upper - lower > 1:
        mid = (lower + upper) // 2
        trial = probe(mid)
        if trial["status"] == "undetermined":
            return unknown(mid, trial)
        if trial["status"] == "feasible":
            upper, best = mid, trial
        else:
            lower, short = mid, trial
    return {**common, "status":"repaired", "minimum_delay_ms":upper, "changes":best["changes"],
            "one_ms_shorter":{"status":"impossible", "delay_ms":lower, **short["certificate"]},
            "probes":probes}
