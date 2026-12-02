"""Weighted selection of fixed reservations with directed changeovers. Python >=3.10."""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Job:
    id: str
    start: int
    end: int
    value: int
    color: int


def validate(jobs, setup):
    n = len(setup)
    if n < 1 or any(len(row) != n for row in setup):
        raise ValueError("setup must be a nonempty square matrix")
    if any(type(v) != int or v < 0 for row in setup for v in row):
        raise ValueError("setup entries must be nonnegative integers")
    if any(row[i] != 0 for i, row in enumerate(setup)):
        raise ValueError("setup diagonal must be zero")
    if any(not isinstance(j.id, str) or not j.id for j in jobs):
        raise ValueError("IDs must be nonempty strings")
    if len({j.id for j in jobs}) != len(jobs):
        raise ValueError("IDs must be unique")
    for j in jobs:
        if any(type(v) != int for v in (j.start, j.end, j.value, j.color)):
            raise ValueError("start, end, value and color must be integers")
        if j.start >= j.end or j.value <= 0 or not 0 <= j.color < n:
            raise ValueError(f"invalid job {j.id}")


def load_case(case):
    if not isinstance(case, dict) or not isinstance(case.get("jobs"), list):
        raise ValueError("case must contain a jobs list")
    setup = case["setup"]
    jobs = [Job(**row) for row in case["jobs"]]
    validate(jobs, setup)
    return jobs, setup


def end_key(j):
    return (j.end, j.start, j.id)


def value(path):
    return sum(j.value for j in path)


def slack(left, right, setup):
    return right.start - left.end - setup[left.color][right.color]


def reconstruct(jobs, prev, i):
    path = []
    while i >= 0:
        path.append(jobs[i])
        i = prev[i]
    return path[::-1]


def indexed(jobs, setup, trace=None):
    """Per-color finish arrays and prefix maxima, keeping first index on ties."""
    jobs = sorted(jobs, key=end_key)
    colors = sorted({j.color for j in jobs})
    ends = {c: [] for c in colors}
    prefix = {c: [] for c in colors}
    prev, scores = [], []
    best_end = -1
    for i, j in enumerate(jobs):
        parent = -1
        gain = 0
        choices = []
        for color in colors:
            cutoff = j.start - setup[color][j.color]
            pos = bisect_right(ends[color], cutoff) - 1
            cand = prefix[color][pos] if pos >= 0 else -1
            if cand >= 0 and (scores[cand] > gain or (scores[cand] == gain and cand < parent)):
                parent, gain = cand, scores[cand]
            if trace is not None:
                choices.append(dict(color=color, cutoff=cutoff,
                                    id=jobs[cand].id if cand >= 0 else None,
                                    value=scores[cand] if cand >= 0 else 0))
        if trace is not None:
            trace.append(dict(job=j.id, candidates=choices,
                              predecessor=jobs[parent].id if parent >= 0 else None,
                              value=gain + j.value))
        prev.append(parent)
        scores.append(gain + j.value)
        history = prefix[j.color]
        winner = history[-1] if history and scores[history[-1]] >= scores[i] else i
        history.append(winner)
        ends[j.color].append(j.end)
        if best_end < 0 or scores[i] > scores[best_end]:
            best_end = i
    return reconstruct(jobs, prev, best_end)


def plain_wis(jobs):
    """Independent ordinary WIS. Prefer excluding the last booking on a tie."""
    jobs = sorted(jobs, key=end_key)
    ends = [j.end for j in jobs]
    scores, jumps, chosen = [0], [], []
    for i, j in enumerate(jobs):
        pos = bisect_right(ends, j.start, 0, i)
        take = scores[pos] + j.value > scores[i]
        jumps.append(pos)
        chosen.append(take)
        scores.append(scores[pos] + j.value if take else scores[i])
    path = []
    i = len(jobs)
    while i:
        if chosen[i-1]:
            path.append(jobs[i-1])
            i = jumps[i-1]
        else:
            i -= 1
    return path[::-1]


def insertion(jobs, setup, priority, trace=None):
    def rank(j):
        first = Fraction(j.value, j.end - j.start) if priority == "density" else j.value
        return (-first, -j.value, j.end, j.start, j.id)
    starts, path = [], []
    for j in sorted(jobs, key=rank):
        pos = bisect_left(starts, j.start)
        neighbors = []
        if pos:
            neighbors.append((path[pos-1], j))
        if pos < len(path):
            neighbors.append((j, path[pos]))
        blocked = next(((a, b) for a, b in neighbors if slack(a, b, setup) < 0), None)
        if trace is not None:
            trace.append(dict(job=j.id, accepted=blocked is None,
                              conflict=[blocked[0].id, blocked[1].id] if blocked else None,
                              slack=slack(*blocked, setup) if blocked else None))
        if blocked is None:
            path.insert(pos, j)
            starts.insert(pos, j.start)
    return path


def solve(jobs, setup, details=False):
    validate(jobs, setup)
    traces = {k: [] if details else None for k in ("exact", "density", "weight")}
    optimum = indexed(jobs, setup, traces["exact"])
    relaxed = plain_wis(jobs)
    paths = {"exact": optimum, "repair": indexed(relaxed, setup),
             "density": insertion(jobs, setup, "density", traces["density"]),
             "weight": insertion(jobs, setup, "weight", traces["weight"])}
    output = {}
    for name, path in paths.items():
        margins = [slack(a, b, setup) for a, b in zip(path, path[1:])]
        if any(x < 0 for x in margins) or len(path) != len(set(path)):
            raise RuntimeError(f"invalid returned path from {name}")
        common = 0
        while common < min(len(path), len(optimum)) and path[common] == optimum[common]:
            common += 1
        diff = None
        if common < max(len(path), len(optimum)):
            diff = dict(position=common, exact=optimum[common].id if common < len(optimum) else None,
                        selected=path[common].id if common < len(path) else None)
        output[name] = dict(value=value(path), path=[j.id for j in path],
                            transition_slack=margins, feasible=True, first_divergence=diff)
    result = dict(schedules=output, relaxed_upper_bound=value(relaxed),
                  relaxed_path=[j.id for j in relaxed])
    if details:
        result["trace"] = traces
    return result
