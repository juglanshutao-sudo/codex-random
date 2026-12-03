"""Exercise budget boundaries, independently seeked pages, and enormous DAG words."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from replay import decimal_text
from validate import command

def budgets(temp):
    saved = temp/"saved.json"
    for steps in ("0", "32"):
        report = command("solve", "examples/square.json", "--save", str(saved),
                         "--budget", "103", "--steps", steps)
        assert report["status"] == "reachable" and report["word_length"] == "2"
        assert command("check", "examples/square.json", str(saved))["program"] == report["program"]
    short = command("solve", "examples/square.json", "--save", str(saved),
                    "--budget", "103", "--display-budget", "2")
    assert short["status"] == "reachable" and short["playback_stop"] == "display_budget"
    assert len(short["steps"]) == 1 and int(short["next_offset"]) == 1
    tail = command("check", "examples/square.json", str(saved), "--offset", short["next_offset"])
    assert tail["start_images"] == short["steps"][-1]["images"]
    assert tail["playback_complete"]
    baseline = saved.read_bytes()
    assert command("solve", "examples/square.json", "--save", str(saved), "--budget", "1", code=3)["status"] == "unknown"
    assert saved.read_bytes() == baseline
    failed = subprocess.run([sys.executable, "-B", "sieve.py", "solve", "examples/square.json",
                             "--save", str(temp/"missing"/"x")], capture_output=True, text=True)
    assert failed.returncode == 2 and json.loads(failed.stdout)["status"] == "reachable"
    assert json.loads(failed.stderr)["status"] == "export_error"
    print("proof budget 103: 0/32 steps both reachable; display cap 2 yields one step + usable saved chain")
    print("pre-proof exhaustion: unknown, existing export intact; export I/O failure: certified stdout + exit 2")

def midpages():
    puzzle = "examples/reverse-twelve.json"
    full = command("solve", puzzle, "--steps", "10000")
    steps = full["steps"]
    assert len(steps) == int(full["word_length"]) == 694
    for offset, size in [(1,1), (19,45), (200,0), (655,15), (691,30), (694,1), (999,9)]:
        row = command("solve", puzzle, "--offset", str(offset), "--steps", str(size))
        at = min(offset, len(steps))
        assert row["start_images"] == steps[at-1]["images"]
        assert int(row["page_start"]) == at
        assert row["steps"] == steps[at:at+size]
        assert int(row["next_offset"]) == min(at + size, len(steps))
    for text in ("-1", "3.0", "1e2", "A"):
        assert command("solve", puzzle, "--offset", text, code=2)["status"] == "error"
    print("12-piece noncommuting reversal: midpage, inverse, empty page, tail, exact/past end, invalid cursors passed")

def enormous(temp):
    # Attach an equivalent representative: r^-1 repeated 2^14500 times
    # equals r^-1 in a group of order three. Its decimal length exceeds 4300.
    puzzle = temp/"circle.json"
    points = list("ABC")
    puzzle.write_text(json.dumps({"points": points, "moves": {"r": list("BCA")}, "target": list("CAB")}))
    path = temp/"circle.chain.json"
    command("solve", str(puzzle), "--save", str(path))
    proof = json.loads(path.read_text())
    nodes = proof["words"]
    nodes.append(["inv", 1])
    for _ in range(14500):
        child = len(nodes) - 1
        nodes.append(["then", child, child])
    root = len(nodes) - 1
    proof["levels"][0]["reps"][2] = root
    path.write_text(json.dumps(proof))
    total = 1 << 14500
    def locations(count):
        return [points[(i - count) % 3] for i in range(3)]
    for offset in (total // 2 + 11, total - 2, total, total + 10):
        row = command("check", str(puzzle), str(path), "--offset", decimal_text(offset), "--steps", "2")
        assert row["word_length"] == decimal_text(total)
        at = min(total, offset)
        assert row["start_images"] == locations(at)
        assert row["steps"] == [{"move":"r", "direction":-1, "images":locations(j)}
                                for j in range(at+1, min(at+2, total)+1)]
        assert row["playback_complete"] == (at+2 >= total)
    nodes[root] = ["then", root-1, 1]  # shorter, but still the same C3 element
    path.write_text(json.dumps(proof))
    assert command("check", str(puzzle), str(path), "--steps", "0")["status"] == "reachable"
    nodes[root] = ["then", root-1, 0]  # only half of the former exponent
    path.write_text(json.dumps(proof))
    assert command("check", str(puzzle), str(path), code=2)["status"] == "error"
    print(f"compact inverse word 2^14500 ({len(decimal_text(total))} decimal digits): direct midpoint and tail states, end clamp, tampered root passed")

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        temp = Path(d)
        budgets(temp)
        midpages()
        enormous(temp)
