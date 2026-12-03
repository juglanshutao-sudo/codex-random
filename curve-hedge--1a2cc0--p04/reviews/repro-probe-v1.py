"""Black-box replays and a separate scalar, analytically solved boundary case."""
import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from decimal import Decimal as D, localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def execute(*args):
    return subprocess.check_output([sys.executable, "-B", *args], cwd=ROOT)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check():
    replayed = {}
    with TemporaryDirectory() as temporary:
        batch = Path(temporary)
        execute("sweep.py", str(batch))
        for file in ("grid.csv", "positions.json"):
            actual = (batch / file).read_bytes()
            assert actual == (ROOT / "evidence" / file).read_bytes()
            replayed[file] = digest(actual)
        for file, command in [
            ("covered.txt", ("curve_hedge.py", "--table", "examples/covered.json")),
            ("covered.json", ("curve_hedge.py", "examples/covered.json")),
            ("v0.json", ("v0.py",)), ("verification.json", ("verify.py",)),
        ]:
            actual = execute(*command)
            assert actual == (ROOT / "evidence" / file).read_bytes()
            replayed[file] = digest(actual)
        with (batch / "grid.csv").open() as handle:
            grid = list(csv.DictReader(handle))
        dimensions = [(r["curve"], r["menu"], r["strategy"], r["shape"], r["shock_bp"]) for r in grid]
        assert len(set(dimensions)) == len(grid) == 1080
        status = Counter(r["status"] for r in grid)
        points = {(r["curve"], r["menu"], r["shock_bp"], r["strategy"]): float(r["surplus_pvbp"])
                  for r in grid if r["status"] == "matched" and r["shape"] == "between_keys" and float(r["shock_bp"])}
        flips = [abs(v) > abs(points[c, m, h, "duration"]) + 1e-8
                 for (c, m, h, s), v in points.items() if s == "key_rates"]
        case = dict(assets_years=[80,100], liabilities=[[1,1]], keys_years=[1,5,12],
                    base_curve=[[1,0]], shock_bp=[-1000,-100,-1,1,100,1000])
        path = batch / "boundary.json"
        path.write_text(json.dumps(case))
        observed = json.loads(execute("curve_hedge.py", str(path)))
        values = []
        with localcontext() as ctx:
            ctx.prec = 50
            # 80a + 100b = 1, a+b=1, with basis-neutral flat zero starting rates.
            for shock in case["shock_bp"]:
                s = D(shock)/10000
                for strategy, weights in (("duration", ("4.95","-3.95")), ("funding", ("0.5","0.5"))):
                    expected = (D(weights[0])*(-80*s).exp() + D(weights[1])*(-100*s).exp() - (-s).exp())*10000
                    value = next(r["surplus_pvbp"] for r in observed["observations"]
                                 if (r["shape"],r["strategy"],r["shock_bp"]) == ("parallel",strategy,shock))
                    assert abs(float(expected)-value) < max(2e-10,1e-12*abs(value))
                    values.append(dict(shock_bp=shock,strategy=strategy,pvbp=value,analytic_pvbp=float(expected)))
        return dict(replays_sha256=replayed, statuses=status, paired_nonzero=len(flips), flips=sum(flips),
                    extra_input=case, extra_positions=observed["positions"], extra_values=values)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2, ensure_ascii=False))
