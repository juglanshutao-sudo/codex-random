"""Cross-check CLI ranked witnesses by the factorial numeral system."""
from math import factorial
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
names = [chr(65+i) for i in range(13)]
total = factorial(len(names))
spec = {"jugs": [{"name": n, "capacity": 1, "start": 0} for n in names],
        "goal": {"volumes": dict.fromkeys(names,1)}, "operations": ["fill"]}
with tempfile.TemporaryDirectory() as directory:
    puzzle = Path(directory, "puzzle.json")
    proof = Path(directory, "witness.json")
    puzzle.write_text(json.dumps(spec))
    for rank in (0, 3141592653, total-1):
        cmd = [sys.executable, "-B", str(root/"jug.py")]
        output = subprocess.check_output(cmd + ["solve",puzzle,"--rank",str(rank)])
        proof.write_bytes(output)
        result = json.loads(output)
        assert result["distance"] == 13 and result["shortest_routes"] == str(total)
        remaining = names.copy()
        backward = []
        remainder = rank
        while remaining:
            position, remainder = divmod(remainder, factorial(len(remaining)-1))
            backward.append(remaining.pop(position))
        selected = [step["move"][1] for step in result["route"]]
        assert selected[::-1] == backward
        verified = json.loads(subprocess.check_output(cmd + ["verify",puzzle,proof]))
        assert verified["route_rank"] == str(rank)
        print(f"{total} optimal routes; rank {rank}; order {''.join(selected)}; verified")
