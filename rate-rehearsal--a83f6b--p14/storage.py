"""Branch-and-bound over legal schedules for dedicated FIFO token slots."""
from engine import analyze

MAX_DEPTH = 64
MAX_BUDGET = 100_000


def minimize(graph, budget=20_000):
    """Return a replayable incumbent and the separately reported search bounds."""
    if type(budget) is not int or not 1 <= budget <= MAX_BUDGET:
        raise ValueError(f"prefix budget must be 1..{MAX_BUDGET}")
    proof = analyze(graph)
    if proof["status"] != "periodic":
        return proof, {"status": "no_period"}
    edges = graph.channels
    counts = proof["repetitions"]
    best = sum(proof["peaks"].values())
    # Every FIFO starts at its initial level; some firing consumes cons tokens,
    # and some firing leaves at least prod tokens after writing to that FIFO.
    floors = tuple(max(e.initial, e.prod, e.cons) for e in edges)
    lower = sum(floors)
    period = len(proof["firings"])
    stats = {"priority_slots": best, "lower": lower, "upper": best,
             "prefixes": 0, "budget": budget, "period": period}
    if lower == best:
        return proof, {**stats, "status": "exact"}
    if period > MAX_DEPTH:
        return proof, {**stats, "status": "length_limit"}
    inputs = {a: [] for a in graph.actors}
    outputs = {a: [] for a in graph.actors}
    for i, e in enumerate(edges):
        inputs[e.dst].append((i, e.cons))
        outputs[e.src].append((i, e.prod))
    initial = [e.initial for e in edges]
    prefix = []
    left = counts.copy()
    visits = 0
    truncated = False

    def search(marking, peaks):
        nonlocal best, visits, truncated
        if best == lower or truncated:
            return
        if visits == budget:
            truncated = True
            return
        visits += 1
        if sum(max(p, floor) for p, floor in zip(peaks, floors)) >= best:
            return
        if len(prefix) == period:
            best = sum(peaks)
            proof["peaks"] = {e.name: n for e, n in zip(edges, peaks)}
            proof["firings"] = prefix.copy()
            return
        for actor in graph.actors:
            if not left[actor] or any(marking[i] < n for i, n in inputs[actor]):
                continue
            next_marking = marking.copy()
            next_peaks = peaks.copy()
            for i, n in inputs[actor]:
                next_marking[i] -= n
            for i, n in outputs[actor]:
                next_marking[i] += n
                next_peaks[i] = max(next_peaks[i], next_marking[i])
            prefix.append(actor)
            left[actor] -= 1
            search(next_marking, next_peaks)
            left[actor] += 1
            prefix.pop()
            if truncated or best == lower:
                return

    search(initial, initial)
    stats.update(status="prefix_limit" if truncated else "exact", prefixes=visits,
                 upper=best, lower=lower if truncated else best)
    return proof, stats
