"""Physically replay the 12-piece reversal, launching a fresh checker per page."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def run(*args):
    result = subprocess.run([sys.executable, "-B", "sieve.py", *args],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)

def main():
    puzzle = "examples/reverse-twelve.json"
    data = json.loads(Path(puzzle).read_text())
    points, moves = data["points"], data["moves"]
    board = dict(zip(points, points))  # destination -> label
    def locations():
        return [next(pos for pos in points if board[pos] == token) for token in points]
    offset = "0"
    first_inverse = None
    with tempfile.TemporaryDirectory() as temp:
        chain = str(Path(temp) / "reverse-proof.json")
        first = run("solve", puzzle, "--save", chain, "--steps", "0")
        print(f"order={first['order']} exact button count={first['word_length']}")
        while True:
            page = run("check", puzzle, chain, "--offset", offset, "--steps", "128")
            assert page["page_start"] == offset and page["start_images"] == locations()
            for i, step in enumerate(page["steps"], start=int(offset) + 1):
                destinations = dict(zip(points, moves[step["move"]]))
                if step["direction"] == -1:
                    destinations = {y: x for x, y in destinations.items()}
                    if first_inverse is None:
                        first_inverse = (i, step["move"])
                board = {destinations[pos]: token for pos, token in board.items()}
                assert step["images"] == locations()
            print(f"page [{offset}, {page['next_offset']}) destinations={''.join(locations())}")
            offset = page["next_offset"]
            if page["playback_complete"]:
                break
            assert page["steps"] and page["playback_stop"] == "step_limit"
    assert locations() == data["target"] and offset == first["word_length"]
    assert first_inverse is not None
    print(f"first inverse at physical press {first_inverse[0]}: {first_inverse[1]} backwards")
    print("all page boundaries, all physical states and final target match")

if __name__ == "__main__":
    main()
