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


def compare_checks(actual, expected, path="checks"):
    if isinstance(expected, dict):
        assert isinstance(actual, dict) and actual.keys() == expected.keys(), path
        for name, value in expected.items():
            compare_checks(actual[name], value, f"{path}.{name}")
    elif isinstance(expected, list):
        assert isinstance(actual, list) and len(actual) == len(expected), path
        for index, (left, right) in enumerate(zip(actual, expected)):
            compare_checks(left, right, f"{path}[{index}]")
    elif type(expected) in (float, int):
        assert type(actual) in (float, int) and near(actual, expected), path
    else:
        assert type(actual) is type(expected) and actual == expected, path


def verdicts(rows):
    by = {(r["tag"], r["method"]): r for r in rows}
    tags = ("coarse", "medium", "fine")
    main = [by[t, m] for t in tags for m in ("sor", "jacobi")]
    converged = all(r["status"] == "converged" for r in main)
    ratios = [int(by[t, "sor"]["updates"]) / int(by[t, "jacobi"]["updates"]) for t in tags]
    orders = [math.log2(float(by[a, m]["actual"]) / float(by[b, m]["actual"]))
              for m in ("sor", "jacobi") for a, b in zip(tags, tags[1:])]
    loose, tight = by["loose", "sor"], by["medium", "sor"]
    return {
        "H1": converged and max(ratios) <= 0.5,
        "H2": converged and min(orders) >= 1.7 and max(orders) <= 2.3,
        "H3": loose["status"] == tight["status"] == "converged"
              and float(loose["residual"]) >= 1e5 * float(tight["residual"])
              and float(loose["actual"]) < 2 * float(tight["actual"]),
    }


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

    checks = json.loads(execute(["bench.mjs", "suite", "--format", "checks"]).stdout)
    published = json.loads((HERE / "evidence/checks.json").read_text())
    compare_checks(published, checks)
    with (HERE / "evidence/runs.csv").open() as src:
        rows = list(csv.DictReader(src))
    assert verdicts(rows) == {key: published[key]["passed"] for key in ("H1", "H2", "H3")}
    trial = [dict(row) for row in rows]
    next(r for r in trial if r["tag"] == "fine" and r["method"] == "sor")["status"] = "capped"
    assert not verdicts(trial)["H1"] and not verdicts(trial)["H2"]
    print("All published checks, CSV-based decisions and a capped counterfactual verified.")
    sensitivity = list(csv.DictReader(io.StringIO(execute(["bench.mjs", "sensitivity"]).stdout)))
    with (HERE / "evidence/relaxation.csv").open() as src:
        saved = list(csv.DictReader(src))
    assert len(saved) == len(sensitivity) == 48
    for a, b in zip(sensitivity, saved):
        assert a.keys() == b.keys()
        for key in a:
            assert a[key] == b[key] or near(a[key], b[key]), key
        # Reverse triangle inequality for the three independently measured distances.
        assert float(a["gapToGridError"]) <= float(a["algebraic"]) + 1e-12
    print("Reproduced all 48 post-protocol relaxation trials and their error bounds.")
