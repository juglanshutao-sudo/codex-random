"""Scalar copies with a surviving location recorded for each entry symbol."""
from collections import deque


def schedule(goal):
    size = len(goal)
    holder = list(range(size))
    readers = [0] * size
    pending = {dst for dst, src in enumerate(goal) if dst != src}
    for dst in pending:
        readers[goal[dst]] += 1
    ready = deque(dst for dst in range(size) if dst in pending and readers[dst] == 0)
    moves = []
    while ready:
        dst = ready.popleft()
        src = goal[dst]
        moves.append((dst, holder[src]))
        # This destination is final. It can supply the old symbol indefinitely.
        holder[src] = dst
        pending.remove(dst)
        readers[src] -= 1
        if readers[src] == 0 and src in pending:
            ready.append(src)

    for start in range(size):
        if start not in pending:
            continue
        cycle = []
        dst = start
        while dst in pending:
            pending.remove(dst)
            cycle.append(dst)
            dst = goal[dst]
        pivot = next((vertex for vertex in cycle if holder[vertex] != vertex), start)
        if holder[pivot] == pivot:
            moves.append((size, pivot))
            holder[pivot] = size
        dst = pivot
        while True:
            src = goal[dst]
            moves.append((dst, holder[src]))
            if src == pivot:
                break
            dst = src
    return moves
