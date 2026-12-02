"""Whole-object compaction with address pins, stable handles and copy budgets."""
from collections import Counter
from dataclasses import asdict, dataclass
from heapq import heappop, heappush
from itertools import groupby
import string

HANDLES = string.ascii_letters + string.digits


def blocks(state):
    cursor = 0
    for handle, group in groupby(state):
        length = sum(1 for _ in group)
        yield handle, cursor, length
        cursor += length


def validate(state, pins, budget):
    if not state or any(cell not in HANDLES + "." for cell in state):
        raise ValueError("layout must contain ASCII letters, digits or dots; one character per byte")
    handles = [handle for handle, _, _ in blocks(state) if handle != "."]
    if len(handles) != len(set(handles)):
        raise ValueError("each handle must occupy a single contiguous run")
    if set(pins) - set(handles):
        raise ValueError("every pinned handle must appear in the layout")
    if type(budget) is not int or budget < 0:
        raise ValueError("budget must be a nonnegative integer")


def shape(state):
    holes = [length for handle, _, length in blocks(state) if handle == "."]
    return max(holes, default=0), sum(length * length for length in holes)


@dataclass(frozen=True)
class Move:
    handle: str
    source: int
    dest: int
    size: int


def candidates(state, pins, remaining, region_only=False):
    """Enumerate valid endpoints; source overlap is permitted by atomic copy."""
    for handle, source, size in blocks(state):
        if handle == "." or handle in pins or size > remaining:
            continue
        vacant = state[:source] + "." * size + state[source + size:]
        for marker, start, length in blocks(vacant):
            if marker != ".":
                continue
            for dest in range(start, start + length - size + 1):
                if region_only and any(byte in pins for byte in state[min(source, dest):max(source, dest)]):
                    continue
                if source != dest:
                    result = vacant[:dest] + handle * size + vacant[dest + size:]
                    yield Move(handle, source, dest, size), result


def stable(state, pins, budget):
    moves = []
    cursor = 0
    for handle, start, size in blocks(state):
        if handle == ".":
            continue
        if handle not in pins and start > cursor and size <= budget:
            moves.append(Move(handle, start, cursor, size))
            budget -= size
            cursor += size
        else:
            cursor = start + size
    return moves


def greedy(state, pins, budget, region_only=False):
    moves = []
    while budget:
        current = shape(state)
        choice = None
        for move, result in candidates(state, pins, budget, region_only):
            geometry = shape(result)
            if geometry <= current:
                continue
            rank = (-geometry[0], -geometry[1], move.size, move.handle, move.dest)
            if choice is None or rank < choice[0]:
                choice = (rank, move, result)
        if choice is None:
            break
        _, move, state = choice
        moves.append(move)
        budget -= move.size
    return moves


def exact(state, pins, budget, region_only=False):
    """Dijkstra over legal layouts; objective max run, then minimum bytes."""
    if len(state) > 12 or budget > 6:
        raise ValueError("exact search supports heaps up to 12 bytes and budgets up to 6")
    origin = state
    best = (shape(state)[0], 0)
    best_state = state
    distance = {state: 0}
    previous = {}
    frontier = [(0, state)]
    while frontier:
        cost, state = heappop(frontier)
        if distance[state] != cost:
            continue
        score = (shape(state)[0], -cost)
        if score > best:
            best, best_state = score, state
        for move, result in candidates(state, pins, budget - cost, region_only):
            next_cost = cost + move.size
            if next_cost < distance.get(result, budget + 1):
                distance[result] = next_cost
                previous[result] = (state, move)
                heappush(frontier, (next_cost, result))
    path = []
    while best_state != origin:
        best_state, move = previous[best_state]
        path.append(move)
    return list(reversed(path))


def replay(state, pins, budget, plan):
    """Verify a plan using a distinct representation with distinguishable bytes."""
    validate(state, pins, budget)
    payload = {(handle, offset) for handle, _, size in blocks(state) if handle != "."
               for offset in range(size)}
    memory = [None if handle == "." else (handle, offset)
              for handle, _, size in blocks(state) for offset in range(size)]
    locations = {handle: (start, size) for handle, start, size in blocks(state) if handle != "."}
    frozen = {handle: locations[handle] for handle in pins}
    cost = 0
    log = []
    current = state
    for move in plan:
        src, dst, size = move.source, move.dest, move.size
        if (move.handle in pins or locations.get(move.handle) != (src, size)
                or dst == src or dst < 0 or dst + size > len(memory)):
            raise ValueError("invalid pinned handle, source, size, or destination")
        if any(cell and cell[0] != move.handle for cell in memory[dst:dst + size]):
            raise ValueError("destination overlaps another live object")
        cost += size
        if cost > budget:
            raise ValueError("plan exceeds copy budget")
        saved = memory[src:src + size]
        memory[src:src + size] = [None] * size
        memory[dst:dst + size] = saved
        locations[move.handle] = (dst, size)
        for handle, (start, length) in locations.items():
            if memory[start:start + length] != [(handle, offset) for offset in range(length)]:
                raise ValueError("invalid payload or handle table")
        if any(locations[handle] != position for handle, position in frozen.items()):
            raise ValueError("pin moved")
        if Counter(cell for cell in memory if cell) != Counter(payload):
            raise ValueError("live byte conservation failed")
        current = "".join("." if byte is None else byte[0] for byte in memory)
        log.append({**asdict(move), "layout": current, "largest": shape(current)[0]})
    return {"final": current, "largest": shape(current)[0], "copied": cost, "moves": log}


def compare(layout, pins, budget, oracle=False):
    validate(layout, pins, budget)
    policies = [("stable", stable), ("greedy", greedy)]
    if oracle:
        policies.append(("exact", exact))
    return {name: replay(layout, pins, budget, policy(layout, pins, budget))
            for name, policy in policies}
