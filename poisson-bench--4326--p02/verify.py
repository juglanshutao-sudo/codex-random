"""Run dense-reference tests and exercise the public CLI and the published dataset."""
import csv
import io
import json
import math
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def execute(args, code=0):
    proc = subprocess.run(["node", *args], capture_output=True, text=True, cwd=HERE)
    if proc.returncode != code:
        raise RuntimeError(f"{args} exited {proc.returncode}, expected {code}\n{proc.stdout}\n{proc.stderr}")
    return proc


def near(a, b):
    return math.isclose(float(a), float(b), rel_tol=3e-7, abs_tol=2e-13)


if __name__ == "__main__":
    print(execute(["solver.test.mjs"]).stdout.strip())
    result = json.loads(execute(["bench.mjs", "run", "--method", "jacobi", "--field", "midband"]).stdout)
    assert result["result"]["sweeps"] == 1
    capped = json.loads(execute(["bench.mjs", "run", "--cap", "0"], 2).stdout)
    assert capped["result"]["status"] == "capped" and capped["result"]["residual"] == 1
    for args in (["--grid", "4x5", "--field", "midband"], ["--omega", "2"], ["--tol", "NaN"],
                 ["--method", "jacobi", "--omega", "1.3"], ["--grid", "500x500"]):
        assert execute(["bench.mjs", "run", *args], 1).stderr.strip()
    print("CLI: one-sweep mode, exhausted budget and five rejected inputs passed.")
    for kind, filename in (("summary", "runs.csv"), ("trace", "traces.csv")):
        fresh = list(csv.DictReader(io.StringIO(execute(["bench.mjs", "suite", "--format", kind]).stdout)))
        with (HERE / "evidence" / filename).open() as f:
            saved = list(csv.DictReader(f))
        assert len(saved) == len(fresh) > 0
        for a, b in zip(fresh, saved):
            assert a.keys() == b.keys()
            for key, x in a.items():
                y = b[key]
                if x != y:
                    assert near(x, y), (kind, key, x, y)
        print(f"{filename}: {len(saved)} rows reproduced.")
