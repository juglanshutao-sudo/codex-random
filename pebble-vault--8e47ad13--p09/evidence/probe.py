"""Independent V0 enumeration. Each layer contains states reached in n moves."""
from collections import deque


def probe(cap, repeat):
    parents = [set(), {0}, {0}, {1, 2}, {0, 3}]
    queue = deque([(frozenset(), frozenset(), 0)])
    seen = set()
    while queue:
        board, retired, moves = queue.popleft()
        if (board, retired) in seen:
            continue
        seen.add((board, retired))
        if 4 in board:
            return moves
        for node, needs in enumerate(parents):
            if node in board:
                queue.append((board - {node}, retired if repeat else retired | {node}, moves + 1))
            elif node not in retired and needs <= board and len(board) < cap:
                queue.append((board | {node}, retired, moves + 1))
    return None


if __name__ == "__main__":
    for cap in (2, 3, 4):
        print(cap, probe(cap, True), probe(cap, False))
