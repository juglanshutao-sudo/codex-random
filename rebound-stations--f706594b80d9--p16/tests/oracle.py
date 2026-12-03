"""Brute force: unfiltered edge-simple walks first, decode endpoints afterwards."""
import itertools
import json
import random
import sys
from functools import lru_cache
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from railway import State, SOUTH, NORTH, FACES, OTHER, arrive, runs


@lru_cache(maxsize=None)
def walks(start, target):
    # Express the graph literally. No production geometry or legal-move helpers.
    edges = [(0,1),(1,2),(3,4),(4,5),(6,7),(7,8),
             (0,3),(3,6),(1,4),(4,7),(2,5),(5,8), (1,9),(7,10)]
    pending = [((start,),tuple(edges))]
    all_paths = []
    while pending:
        path, unused = pending.pop()
        for pair in unused:
            if path[-1] not in pair:
                continue
            a,b = pair
            end = a if b == path[-1] else b
            if end >= 9 and end != target:
                continue
            longer = path + (end,)
            all_paths.append(longer)
            if end < 9:
                pending.append((longer,tuple(e for e in unused if e != pair)))
    return all_paths


def truth(s):
    cells = s.tiles
    occupied = [i for i in range(9) if cells[i]]
    if not occupied:
        return set()
    row = (max if s.side == SOUTH else min)(occupied)//3
    expected = set()
    for start in [i for i in occupied if i//3 == row]:
        for path in walks(start,9 if s.side == SOUTH else 10):
            if len(path)-1 > 3*len(occupied):
                continue
            idx, relays = 0, []
            while idx < len(path)-1:
                point = path[idx]
                end = idx + int(cells[point][0])
                if end >= len(path) or any(cells[p] and p != start for p in path[idx+1:end]):
                    break
                stop = path[end]
                if stop != start and cells[stop]:
                    if stop in relays:
                        break
                    relays.append(stop)
                else:
                    if end == len(path)-1:
                        board = [t[::-1] if i in relays else t for i,t in enumerate(cells)]
                        board[start] = ""
                        board[stop] = cells[start]
                        expected.add((path,tuple(relays),tuple(board),OTHER[s.side]))
                    break
                idx = end
    return expected


def check():
    boards = []
    for k in range(3):
        for placement in itertools.combinations(range(9),k):
            for faces in itertools.product(FACES,repeat=k):
                board = [""]*11
                for i,face in zip(placement,faces):
                    board[i] = face
                boards.append(tuple(board))
    rng = random.Random(1602)
    for k in (3,4,5,6):
        for _ in range(30):
            board = [""]*11
            for i in rng.sample(range(9),k):
                board[i] = rng.choice(FACES)
            boards.append(tuple(board))
    path_count = state_count = 0
    witness = None
    for board in boards:
        for side in (SOUTH,NORTH):
            state = State(3,board,side)
            truth_set = truth(state)
            actual = set()
            ends = {}
            for r in runs(state):
                after = arrive(state,r)
                actual.add((r.path,r.relays,after.tiles,after.side))
                key = (r.path[0],r.path[-1])
                if witness is None and key in ends and ends[key][1] != after.tiles:
                    witness = {"board":board,"side":side,"first":ends[key],
                               "alternative":[r.path,after.tiles],"coordinates":"0-8 in row order, 9 and 10 are goals"}
                ends[key] = (r.path,after.tiles)
            if actual != truth_set:
                raise AssertionError((state, actual ^ truth_set))
            if len(runs(state)) != len(actual):
                raise AssertionError("Duplicate path")
            path_count += len(actual)
            state_count += len({(i[2],i[3]) for i in actual})
    assert witness is not None
    return {"exhaustive_boards_0_to_2":len(boards)-120,"seeded_dense_boards":120,
            "turn_positions":2*len(boards),"full_paths_checked":path_count,
            "distinct_results_summed_per_position":state_count,"mismatches":0,"same_end_witness":witness}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
