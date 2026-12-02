"""Gaussian-prior Bradley–Terry fit using damped Newton and dense Cholesky."""
import math
from collections import Counter, deque
from itertools import combinations

PRECISION = 1.0


def sigmoid(value):
    z = math.exp(-abs(value))
    return 1 / (1 + z) if value >= 0 else z / (1 + z)


def cholesky(matrix):
    n = len(matrix)
    lower = [[0.0] * n for _ in matrix]
    for i in range(n):
        for j in range(i + 1):
            entry = matrix[i][j] - sum(lower[i][k] * lower[j][k] for k in range(j))
            lower[i][j] = math.sqrt(entry) if i == j else entry / lower[j][j]
    return lower


def solve(lower, rhs):
    n = len(rhs)
    y = [0.0] * n
    for i in range(n):
        y[i] = (rhs[i] - sum(lower[i][j] * y[j] for j in range(i))) / lower[i][i]
    for i in reversed(range(n)):
        y[i] = (y[i] - sum(lower[j][i] * y[j] for j in range(i + 1, n))) / lower[i][i]
    return y


def objective(scores, counts):
    penalty = 0.5 * PRECISION * sum(s * s for s in scores)
    for (i, j), count in counts.items():
        d = scores[j] - scores[i]
        penalty += count * (max(0.0, d) + math.log1p(math.exp(-abs(d))))
    return penalty


def fit(n, counts):
    scores = [0.0] * n
    for iteration in range(80):
        grad = [PRECISION * s for s in scores]
        hess = [[float(i == j) * PRECISION for j in range(n)] for i in range(n)]
        for (i, j), count in counts.items():
            p = sigmoid(scores[j] - scores[i])
            grad[i] -= count * p
            grad[j] += count * p
            w = count * p * (1 - p)
            hess[i][i] += w
            hess[j][j] += w
            hess[i][j] -= w
            hess[j][i] -= w
        lower = cholesky(hess)
        step = solve(lower, grad)
        if max(abs(d) for d in step) < 1e-9:
            cov = [solve(lower, [float(i == j) for j in range(n)]) for i in range(n)]
            return scores, cov, iteration, max(map(abs, grad))
        loss = objective(scores, counts)
        rate = 1.0
        while rate >= 2 ** -28:
            trial = [s - rate * d for s, d in zip(scores, step)]
            if objective(trial, counts) <= loss + 1e-14 * max(1.0, loss):
                scores = trial
                break
            rate *= 0.5
        else:
            raise ValueError("Newton step failed to reduce the objective")
    raise ValueError("Model fit did not converge")


def neighbors_for(n, counts):
    neighbors = [set() for _ in range(n)]
    for i, j in counts:
        neighbors[i].add(j)
        neighbors[j].add(i)
    return neighbors


def components(n, counts):
    neighbors = neighbors_for(n, counts)
    groups = []
    visited = set()
    for i in range(n):
        if i in visited:
            continue
        stack, group = [i], []
        visited.add(i)
        while stack:
            v = stack.pop()
            group.append(v)
            new = neighbors[v] - visited
            stack.extend(new)
            visited.update(new)
        groups.append(sorted(group))
    return groups


def first_cycle(graph):
    """One directed majority cycle suffices to witness an inconsistent total order."""
    done = set()
    path = []
    positions = {}

    def search(v):
        positions[v] = len(path)
        path.append(v)
        for w in graph[v]:
            if w in positions:
                return path[positions[w]:] + [w]
            if w not in done:
                result = search(w)
                if result:
                    return result
        path.pop()
        del positions[v]
        done.add(v)
        return None

    for v in range(len(graph)):
        if v not in done:
            result = search(v)
            if result:
                return result
    return []


def observations(items, votes):
    ids = [item["id"] for item in items]
    index = {v: i for i, v in enumerate(ids)}
    counts = Counter((index[v["winner"]], index[v["loser"]]) for v in votes)
    return ids, index, counts


def gap_variance(cov, i, j):
    return cov[i][i] + cov[j][j] - 2 * cov[i][j]


def contrast(items, active, a, b):
    """Compute a two-candidate contrast and show a shortest chain of recorded comparisons."""
    ids, index, counts = observations(items, active)
    if a == b:
        raise ValueError("choose two different candidates")
    if a not in index or b not in index:
        raise ValueError("unknown candidate ID")
    i, j = index[a], index[b]
    adjacent = neighbors_for(len(ids), counts)
    previous = {i: None}
    queue = deque([i])
    while queue and j not in previous:
        start = queue.popleft()
        for end in sorted(adjacent[start]):
            if end not in previous:
                previous[end] = start
                queue.append(end)
    report = dict(a=a, b=b, label_a=items[i]["label"], label_b=items[j]["label"],
                  a_wins=counts[i, j], b_wins=counts[j, i], basis="disconnected",
                  route=[], difference=None, difference_sd=None, interval95=None, p_higher=None)
    if j not in previous:
        return report

    path = [j]
    while path[-1] != i:
        path.append(previous[path[-1]])
    path.reverse()
    by_pair = {}
    for v in active:
        by_pair.setdefault(frozenset((v["winner"], v["loser"])), []).append(v)
    for x, y in zip(path, path[1:]):
        pair = frozenset((ids[x], ids[y]))
        report["route"].append(dict(a=ids[x], b=ids[y], a_wins=counts[x, y], b_wins=counts[y, x],
                                    votes=[{k: v[k] for k in ("id", "winner", "loser", "note")}
                                           for v in by_pair[pair]]))
    scores, cov, _, _ = fit(len(ids), counts)
    delta = scores[i] - scores[j]
    sd = math.sqrt(gap_variance(cov, i, j))
    report.update(basis="direct" if len(path) == 2 else "indirect",
                  difference=delta, difference_sd=sd,
                  interval95=[delta - 1.96*sd, delta + 1.96*sd],
                  p_higher=0.5*math.erfc(-delta / (math.sqrt(2)*sd)))
    return report


def analyze(items, votes):
    ids, _, counts = observations(items, votes)
    n = len(ids)
    scores, cov, iterations, residual = fit(n, counts)
    groups = components(n, counts)
    membership = {v: g for g, group in enumerate(groups) for v in group}
    graph = [[] for _ in ids]
    opposing, direct = [], []
    degrees = Counter()
    best = None
    for i, j in combinations(range(n), 2):
        forward, reverse = counts[i, j], counts[j, i]
        total = forward + reverse
        degrees[i] += total
        degrees[j] += total
        row = dict(a=ids[i], b=ids[j], a_wins=forward, b_wins=reverse)
        if total:
            direct.append(row)
        if min(forward, reverse):
            opposing.append(row)
        if forward > reverse:
            graph[i].append(j)
        if reverse > forward:
            graph[j].append(i)
        variance = gap_variance(cov, i, j)
        p = sigmoid(scores[i] - scores[j])
        gain = 0.5 * math.log1p(p * (1 - p) * variance)
        bridge = membership[i] != membership[j]
        key = (bridge, round(gain, 12), -total, -i, -j)
        if best is None or key > best[0]:
            best = key, dict(a=ids[i], b=ids[j], bridge=bridge, logdet_gain=gain,
                             difference_sd=math.sqrt(variance), fitted_p_a=p,
                             previous_comparisons=total)
    ranking = []
    for group_no, group in enumerate(groups, 1):
        group.sort(key=lambda i: (-round(scores[i], 10), i))
        for pos, i in enumerate(group, 1):
            if pos == 1 or round(scores[i], 10) != round(scores[group[pos-2]], 10):
                rank = pos
            sd = math.sqrt(cov[i][i])
            ranking.append(dict(group=group_no, rank=rank, id=ids[i], label=items[i]["label"],
                                score=scores[i], score_sd=sd, votes=degrees[i],
                                interval95=[scores[i] - 1.96 * sd, scores[i] + 1.96 * sd]))
    return dict(components=[[ids[v] for v in sorted(group)] for group in groups],
                rankings=ranking, suggested=best[1], direct=direct, opposing=opposing,
                majority_cycle=[ids[v] for v in first_cycle(graph)],
                active_votes=len(votes), iterations=iterations, max_abs_gradient=residual)
