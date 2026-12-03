"""Independent enumerator stores the label AT each position; engine stores images."""
from collections import deque
from copy import deepcopy
from itertools import combinations_with_replacement, permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from audit import query, verify
from replay import page
from core import Budget, Invalid, construct

def advance(board, move):
    new = list(board)
    for source, destination in enumerate(move):
        new[destination] = board[source]
    return tuple(new)

def images(board):
    return tuple(board.index(token) for token in range(len(board)))

def enumerate_boards(n, moves):
    start = tuple(range(n))
    seen, queue = {start}, deque([start])
    while queue:
        board = queue.popleft()
        for move in moves.values():
            following = advance(board, move)
            if following not in seen:
                queue.append(following)
                seen.add(following)
    return {images(board) for board in seen}

def unlimited():
    return Budget(2000000)

def compare(n, moves):
    points = list(map(str, range(n)))
    expected = enumerate_boards(n, moves)
    proof = construct(points, moves, unlimited())
    checked = verify(points, moves, proof, unlimited())
    assert checked[2] == len(expected)
    count = 0
    for target in permutations(range(n)):
        result = query(points, target, proof, checked)
        positive = target in expected
        assert (result["status"] == "reachable") == positive
        if positive:
            played = page(points, proof["words"], checked[0], result["program"], target, 0, 10000, unlimited())
            actions = played["steps"]
            assert played["playback_complete"] and int(played["word_length"]) == len(actions)
            board = tuple(range(n))
            for action in actions:
                move = moves[action["move"]]
                board = advance(board, move if action["direction"] == 1 else images(move))
            assert images(board) == target
        count += 1
    return count

def tamper():
    moves = {"cycle":(1,2,3,0), "swap":(1,0,2,3)}
    points = list("ABCD")
    correct = construct(points, moves, unlimited())
    examples = {}
    p = deepcopy(correct)
    p["levels"][0]["reps"][2] = 0
    examples["representative"] = p
    p = deepcopy(correct)
    p["levels"][1]["gens"].pop()
    examples["stabilizer deletion"] = p
    p = deepcopy(correct)
    p["words"][1] = ["move", "swap"]
    examples["changed move node"] = p
    p = deepcopy(correct)
    p["levels"][0]["reps"][2] = None
    examples["orbit deletion"] = p
    p = deepcopy(correct)
    p["words"][1] = ["then", 1, 0]
    examples["cyclic word node"] = p
    p = deepcopy(correct)
    p["levels"].pop()
    examples["truncated chain"] = p
    for name, damaged in examples.items():
        try:
            verify(points, moves, damaged, unlimited())
        except Invalid as exc:
            print(f"mutation {name} rejected: {exc}")
        else:
            raise AssertionError(name)

def command(*args, code=0):
    result = subprocess.run([sys.executable, "-B", "sieve.py", *args], capture_output=True, text=True)
    assert result.returncode == code, result
    return json.loads(result.stdout if code == 0 else result.stderr)

if __name__ == "__main__":
    count = groups = 0
    small = list(permutations(range(3)))
    cases = [(3, {"L": a, "R": b}) for a, b in combinations_with_replacement(small, 2)]
    cases += [(1, {}), (4, {"r":(1,2,3,0)}),
              (4, {"r":(1,2,3,0), "s":(0,3,2,1)}),
              (4, {"r":(1,2,3,0), "s":(1,0,2,3)}),
              (5, {"u":(1,2,0,3,4), "v":(0,1,3,4,2)}),
              (6, {"r":(1,2,3,4,0,5), "s":(1,0,2,3,4,5)})]
    for n, moves in cases:
        count += compare(n, moves)
        groups += 1
    print(f"closure oracle: {groups} presentations, {count} targets, all orders, decisions and positive replays match")
    tamper()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"chain.json"
        checked = command("solve", "examples/square.json", "--save", str(path))
        assert command("check", "examples/square.json", str(path)) == checked
        assert [s["move"] for s in checked["steps"]] == ["rotate", "swap"]
        assert command("solve", "examples/square.json", "--steps", "1")["playback_complete"] is False
        assert command("solve", "examples/fixed.json")["steps"] == []
        assert command("solve", "examples/locked-ring.json")["trace"][-1] == {"base":"B","image":"C","orbit":["B"]}
        assert command("solve", "examples/bad.json", code=2)["status"] == "error"
        assert command("solve", "examples/square.json", "--budget", "1", code=3)["status"] == "unknown"
        bad = Path(tmp)/"bad.json"
        bad.write_text('{"points":["X"],"moves":{},"target":["X"],"target":["X"]}')
        assert command("solve", str(bad), code=2)["status"] == "error"
    print("CLI: factor direction, saved chain round trip, bounded playback, empty group, deep failure, malformed/duplicate input and exhausted budget passed")
