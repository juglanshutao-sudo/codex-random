"""Reproduce the release and check independently enumerable definitions."""
import csv
import gzip
import itertools
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import study
import population


HERE = Path(__file__).resolve().parent


def verify_enumeration():
    for values in ((-1, 0, 2), (1, 1, 1), (0, 0, 1, 1, 4), (0, 1, 2, 3, 4)):
        n = len(values)
        medians = sorted(sorted(sample)[n//2] for sample in itertools.product(values, repeat=n))
        for threshold in set(values):
            j = sum(value <= threshold for value in values)
            assert sum(m <= threshold for m in medians) == study.median_cdf_count(n, j)
        for target in (1, 39):
            endpoint = medians[math.ceil(Fraction(len(medians)*target, 40))-1]
            assert values[study.bootstrap_rank(n, target)-1] == endpoint
    # Enumerate all binary sign strings, checking that one more inward rank
    # would be too narrow at n=7 and 15.
    for n in (7, 15):
        counts = Counter(map(sum, itertools.product((0, 1), repeat=n)))
        _, (lo, hi) = study.interval_ranks(n)
        observed = sum(counts[c] for c in range(lo, hi))
        assert 100*observed >= 95*2**n
        assert 100*(observed-counts[lo]-counts[hi-1]) < 95*2**n


def verify_boundaries():
    grid = study.Grid(Fraction("0.2"), Fraction("0.5"))
    assert grid.lower_median(Fraction(0)) == Fraction("-0.1")
    assert grid.center(grid.index(Fraction(0))) == Fraction("0.1")
    assert grid.center(grid.index(Fraction("-0.2"))) == Fraction("-0.1")
    xs = sorted(map(Fraction, ["-0.7", "-0.3", "0", "0.01", "0.02", "0.03", "0.5"]))
    _, results = study.trial(7, xs, Fraction(0), grid)
    assert results[0][:2] == (Fraction("-0.3"), Fraction("0.1"))
    assert results[1][:2] == (Fraction("-0.7"), Fraction("0.5"))
    assert results[2][:2] == (Fraction("-0.8"), Fraction("0.6"))


def run_cli(*args, success=True):
    result = subprocess.run([sys.executable, str(HERE/"study.py"), *map(str, args)],
                            text=True, capture_output=True)
    assert (result.returncode == 0) == success, result.stderr
    return result


def verify_translation_scale_precision():
    for location, scale in [(Fraction("1e18") + Fraction(".1"), Fraction(1)),
                            (Fraction(".1"), Fraction("1e-20"))]:
        raw = study.draw_sample("resolution-test", 15, Fraction(0), Fraction(1))
        shifted = study.draw_sample("resolution-test", 15, location, scale)
        assert shifted == [location + scale*z for z in raw], "affine transform lost dispersion"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/"custom"
        run_cli("--out", out, "--sizes", 7, "--widths", 0,
                "--location", ".1", "--scale", "1e-20", "--replicates", 20)
        with gzip.open(out/"trials.csv.gz", "rt") as csvfile:
            for row in csv.DictReader(csvfile):
                low, high, target = (Fraction(row[k]) for k in ("lo_exact","hi_exact","latent_exact"))
                assert low < high
                assert int(low <= target <= high) == int(row["covers_latent"])


def verify_population():
    from statistics import NormalDist
    n = 7
    grid = study.Grid(Fraction(2), Fraction(0))
    # Collapse all negative and all positive recorded centers to {-2,+2}.
    # This preserves each interval inclusion test for target zero, including half-bin expansion.
    tail = NormalDist().cdf(-1)
    masses = {-2: tail, 0: 1-2*tail, 2: tail}
    values = {method: [] for method in study.METHODS}
    for draws in itertools.product(masses, repeat=n):
        prob = math.prod(masses[x] for x in draws)
        sorted_draws = sorted(draws)
        for method, bounds, pad in (("percentile", (1,5), 0), ("sign", (0,6), 0),
                                     ("sign_half_bin", (0,6), 1)):
            if sorted_draws[bounds[0]]-pad <= 0 <= sorted_draws[bounds[1]]+pad:
                values[method].append(prob)
    for method, probabilities in values.items():
        assert abs(math.fsum(probabilities)-population.coverage(n, grid, 0, 1, method, 0)) < 1e-13
    extreme = Fraction(10)**600
    assert population.normal_cdf(extreme, Fraction(0), Fraction(1)) == 1
    assert population.normal_cdf(-extreme, Fraction(0), Fraction(1)) == 0
    g = study.Grid(Fraction(2), Fraction(1,5))
    assert abs(population.coverage(51,g,0,1,"percentile",0)-0.0811319888016) < 1e-12
    for width, reference in [(6,5.637257056598616e-40),(8,9.156106805797486e-70)]:
        grid = study.Grid(Fraction(width), Fraction(1,100))
        observed = population.coverage(51,grid,0,1,"percentile",0)
        assert math.isclose(observed,reference,rel_tol=2e-11), observed
    # Verify default theory table independently of Monte Carlo draws.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/"population.csv"
        subprocess.run([sys.executable, str(HERE/"population.py"), str(HERE/"evidence/main/config.json"), str(out)],
                       check=True)
        assert out.read_bytes() == (HERE/"evidence/population.csv").read_bytes()
    print("PASS: 2187 discrete sample sequences and all 84 released population probabilities")


def verify_release():
    source = HERE/"evidence/main"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/"main"
        run_cli("--out", out)
        for filename in ("trials.csv.gz", "summary.csv"):
            assert (source/filename).read_bytes() == (out/filename).read_bytes(), filename
        for args in (["--sizes", "8"], ["--widths", "-1"], ["--scale", "0"],
                     ["--phases", "1"], ["--location", "NaN"], ["--replicates", "1"]):
            run_cli("--out", Path(tmp)/"invalid", *args, success=False)
            assert not (Path(tmp)/"invalid").exists()
        run_cli("--out", out, success=False)
    with (source/"summary.csv").open() as stream:
        cells = list(csv.DictReader(stream))
    assert len(cells) == 42
    for r in cells:
        if r["width"] == "0.0" and r["method"] == "sign":
            n = int(r["n"])
            # Fixed independently derived order ranks for the two declared designs.
            lo = {15: 4, 51: 19}[n]
            exact = sum(math.comb(n, count) for count in range(lo, n-lo+1)) / 2**n
            se = math.sqrt(exact*(1-exact)/1000)
            assert abs(float(r["latent_coverage"])-exact) <= 4*se
            print(f"n={n} continuous sign coverage: exact {exact:.6f}, empirical {r['latent_coverage']}")
    with gzip.open(source/"trials.csv.gz", "rt") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 42000
    primary = [r for r in rows if r["n"]=="51" and r["method"]=="percentile"]
    raw = {r["trial_seed"]: int(r["covers_latent"]) for r in primary if r["width"] == "0.0"}
    rounded = [r for r in primary if r["width"] == "2.0" and r["phase"] == "0.2"]
    assert len(raw) == len(rounded) == 1000
    diff = [raw[r["trial_seed"]] - int(r["covers_latent"]) for r in rounded]
    assert sum(diff) == 867 and sum(int(r["covers_rounded"]) for r in rounded) == 1000
    assert sum(r["lo"] == r["hi"] for r in rounded) == 919
    v0 = json.loads(subprocess.check_output([sys.executable, str(HERE/"probe.py")]))
    assert v0 == json.loads((HERE/"evidence/v0-probe.json").read_text())


if __name__ == "__main__":
    verify_enumeration()
    verify_boundaries()
    verify_translation_scale_precision()
    verify_population()
    verify_release()
    print("PASS: enumeration, sign theory, boundary cases, input validation, paired data and full release replay")
