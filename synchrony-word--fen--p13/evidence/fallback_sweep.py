"""Reproduce the effect of fallback with a one-subset exact-search budget."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(__file__).resolve().parents[1] / "synchrony.py"
with tempfile.TemporaryDirectory() as tmp:
    source, report = Path(tmp) / "dfa.json", Path(tmp) / "result.json"
    print("states,pair_lower_bound,known_cerny_threshold,witness_length,verified")
    for n in (4, 8, 16, 40, 80):
        states = [str(i) for i in range(n)]
        table = {q: {"a": "0" if i == n-1 else q, "b": states[(i+1) % n]} for i,q in enumerate(states)}
        source.write_text(json.dumps({"states": states, "alphabet": ["a","b"], "transitions": table}))
        solve = subprocess.run([sys.executable, "-B", script, "solve", source, "--json", "--fallback",
                                "--max-subsets", "1"], capture_output=True)
        if solve.returncode != 3:
            raise RuntimeError(solve.stderr)
        report.write_bytes(solve.stdout)
        check = subprocess.run([sys.executable, "-B", script, "verify", source, report],
                               capture_output=True, check=True)
        result = json.loads(check.stdout)
        threshold = (n-1)**2
        assert result["verified"] and result["min_length"] <= threshold <= result["max_length"]
        print(n, result["min_length"], threshold, result["max_length"], result["verified"], sep=",")
