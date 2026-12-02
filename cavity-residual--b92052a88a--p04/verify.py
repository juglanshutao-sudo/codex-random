"""Re-run and independently audit the saved traces. Run with python verify.py."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

import cavity

ROOT = Path(__file__).resolve().parent


def command(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, capture_output=True, text=True)


def main():
    probe = command("evidence/v0/probe.py")
    assert probe.returncode == 0 and probe.stdout == (ROOT/"evidence/v0/raw.csv").read_text()
    assert len(list(csv.DictReader(io.StringIO(probe.stdout)))) == 15
    count = 0
    for path in sorted((ROOT/"examples").glob("*.json")):
        case = json.loads(path.read_text())
        folder = ROOT/"demo"/path.stem
        oracle = json.loads((folder/"summary.json").read_text())
        assert json.loads((folder/"case.json").read_text()) == case
        summary, rows = cavity.run(case, oracle["budget"], oracle["memory"], oracle["target"])
        with (folder/"trace.csv").open() as f:
            saved = list(csv.DictReader(f))
        assert len(rows) == len(saved) == 2 * oracle["budget"]
        F, rho, E = cavity.validated(case)
        A = np.eye(len(F)) - np.diag(rho) @ F
        xstar = np.asarray(summary["reference"])
        assert np.max(abs(A @ xstar - E)) < 2e-10
        if path.stem == "uniform":
            np.testing.assert_allclose(xstar, E/(1-rho), rtol=5e-12)
        for method in ("plain", "anderson"):
            result = summary["methods"][method]
            assert result["first_true"] == oracle["methods"][method]["first_true"]
            group = [r for r in rows if r["method"] == method]
            assert [r["products"] for r in group] == list(range(1, len(group)+1))
            if path.stem == "black":
                assert result["first_true"] == 2
            if path.stem in ("strong", "weak"):
                assert (result["first_true"] is None) if method == "plain" else (result["first_true"] <= 30)
        for row, archive in zip(rows, saved):
            assert row["method"] == archive["method"] and row["products"] == int(archive["products"])
            x = np.array(json.loads(row["J"]))
            res = E - A @ x
            tol = 32*np.finfo(float).eps*len(E)*max(1, abs(x).max(), abs(xstar).max())
            np.testing.assert_allclose(row["residual_inf"], max(abs(res)), rtol=1e-9, atol=tol)
            assert abs(row["energy_defect"] - sum(res)) <= tol
            assert row["minimum_J"] >= 0
            assert row["error_inf"] <= row["bound_inf"] + tol/(1-summary["q"])
            np.testing.assert_allclose(float(archive["error_inf"]), row["error_inf"], rtol=1e-5, atol=1e-8)
            count += 1
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/"run"
        args = ("cavity.py", "run", "examples/strong.json", "--budget", 1, "--out", out)
        assert command(*args).returncode == 0
        assert len((out/"trace.csv").read_text().splitlines()) == 3
        assert command(*args).returncode == 2
        bad = Path(tmp)/"invalid.json"
        for model in (
            dict(F=[[0.8, .2], [.5,.5]], rho=[.9,.9], emission=[1,0]),
            dict(F=[[.9]], rho=[.9], emission=[1]),
            dict(F=[[1]], rho=[1.0], emission=[1]),
            dict(F=[[1]], rho=[.9], emission=[-1]),
        ):
            bad.write_text(json.dumps(model))
            assert command("cavity.py","run",bad,"--out",Path(tmp)/"invalid-run").returncode == 2
    img = np.array([1., 2.])
    hist = [(img, img)]
    assert cavity.mixed_step(hist, img, img, 4)[1] == "restart_rank" and hist == []
    print(f"PASS: V0 exact replay, {count} audited state rows, analytic and black controls, "
          "budget accounting, conservation, contraction, rollback and CLI input guards.")


if __name__ == "__main__":
    main()
