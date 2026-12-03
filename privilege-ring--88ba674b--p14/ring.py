"""Explicit finite transition graph for the central-daemon K-state ring."""
from collections import Counter, deque

MAX_STATES = 32768


def dimensions(n, k):
    if type(n) is not int or not 2 <= n <= 32:
        raise ValueError("节点数 n 须为 2 到 32 的整数")
    if type(k) is not int or not 2 <= k <= 256:
        raise ValueError("模数 K 须为 2 到 256 的整数")


def choices(values, k):
    """Yield the enabled node and its new local value in index order."""
    for i, value in enumerate(values):
        left = values[i - 1]
        if i == 0:
            if left == value:
                yield i, (value + 1) % k
        elif left != value:
            yield i, left


def frame(values, k):
    enabled = [i for i, _ in choices(values, k)]
    return dict(state=list(values), enabled=enabled, tokens=len(enabled), legal=len(enabled) == 1)


def trace(start, k, moves, kind="walk"):
    dimensions(len(start), k)
    if any(type(v) is not int or not 0 <= v < k for v in start):
        raise ValueError("每个计数器须为 0 到 K−1 的整数")
    values = list(start)
    rows = [frame(values, k)]
    for step, node in enumerate(moves, 1):
        enabled = dict(choices(values, k))
        if type(node) is not int or node not in enabled:
            raise ValueError(f"第 {step} 步节点 {node} 未使能，可选 {list(enabled)}")
        values[node] = enabled[node]
        rows.append(frame(values, k))
    return dict(format="privilege-ring/1", n=len(start), k=k, kind=kind,
                moves=list(moves), frames=rows)


def analyze(n, k, start=None):
    dimensions(n, k)
    size = k ** n
    if size > MAX_STATES:
        raise ValueError(f"{size} 个状态超过穷举上限 {MAX_STATES}，可用 play 手动调度")
    weights = [k ** (n - i - 1) for i in range(n)]

    def unpack(s):
        return [s // w % k for w in weights]

    graph = []
    legal = []
    for s in range(size):
        values = unpack(s)
        outgoing = [(i, s + (v - values[i]) * weights[i]) for i, v in choices(values, k)]
        if not outgoing:
            raise RuntimeError("发现无可执行节点的状态")
        graph.append(outgoing)
        legal.append(len(outgoing) == 1)

    parents = [[] for _ in graph]
    outstanding = [0] * size
    bad_edges = 0
    closure_violations = 0
    for s, outgoing in enumerate(graph):
        for _, t in outgoing:
            if legal[s]:
                closure_violations += int(not legal[t])
            else:
                parents[t].append(s)
                outstanding[s] += 1
                bad_edges += int(not legal[t])

    # A state is settled only after ALL its successors have a finite rank.
    rank = [0] * size
    queue = deque(s for s in range(size) if legal[s])
    while queue:
        t = queue.popleft()
        for s in parents[t]:
            rank[s] = max(rank[s], rank[t] + 1)
            outstanding[s] -= 1
            if outstanding[s] == 0:
                queue.append(s)

    unbounded = sum(c > 0 for c in outstanding)
    if unbounded:
        s = next(i for i, count in enumerate(outstanding) if count)
        seen = {}
        moves = []
        while s not in seen:
            seen[s] = len(moves)
            node, s = next((node, t) for node, t in graph[s] if outstanding[t])
            moves.append(node)
        witness = trace(unpack(s), k, moves[seen[s]:], "illegal-cycle")
    else:
        s = max(range(size), key=rank.__getitem__)
        longest_start = unpack(s)
        moves = []
        while rank[s]:
            node, s = next((node, t) for node, t in graph[s] if rank[t] == rank[s] - 1)
            moves.append(node)
        witness = trace(longest_start, k, moves, "max-recovery")
    selected = None
    if start is not None:
        if len(start) != n:
            raise ValueError("指定初态的节点数须等于 n")
        trace(start, k, [])
        origin = sum(v * w for v, w in zip(start, weights))
        # Breadth first search finds a fastest legal exit from this start.
        incoming = {origin: None}
        pending = deque([origin])
        while pending:
            target = pending.popleft()
            if legal[target]:
                break
            for node, child in graph[target]:
                if child not in incoming:
                    incoming[child] = (target, node)
                    pending.append(child)
        fastest = None
        if legal[target]:
            schedule = []
            while target != origin:
                target, node = incoming[target]
                schedule.append(node)
            fastest = trace(start, k, list(reversed(schedule)))
        s = origin
        moves = []
        if outstanding[s]:
            seen = {}
            while s not in seen:
                seen[s] = len(moves)
                node, s = next((i, t) for i, t in graph[s] if outstanding[t])
                moves.append(node)
            join = seen[s]
            prefix = trace(start, k, moves[:join])
            cycle = trace(unpack(s), k, moves[join:], "illegal-cycle")
            selected = dict(start=start, fastest=fastest, worst_steps=None,
                            prefix=prefix, cycle=cycle)
        else:
            while rank[s]:
                node, s = next((i, t) for i, t in graph[s] if rank[t] == rank[s] - 1)
                moves.append(node)
            selected = dict(start=start, fastest=fastest, worst_steps=len(moves),
                            slowest=trace(start, k, moves))
    counts = Counter(r for s, r in enumerate(rank) if not outstanding[s])
    return dict(n=n, k=k, states=size, transitions=sum(map(len, graph)),
                legal_states=sum(legal), illegal_states=size-sum(legal),
                illegal_to_illegal=bad_edges, closure_violations=closure_violations,
                unbounded_starts=unbounded, worst_steps=None if unbounded else max(rank),
                finite_rank_counts=dict(sorted(counts.items())), witness=witness, selected=selected)
