"""Run against a versioned project directory. Computes expectations without SymPy."""
from fractions import Fraction as Q
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

project = Path(sys.argv[1]).resolve()

def run(*argv):
    return subprocess.run([sys.executable, "-B", *argv], text=True, capture_output=True, cwd=project)

def record(ratio, first="1", lower=2, upper=7):
    out = run("ledger.py", "solve", "--range", str(lower), str(upper), "--first=" + first, "--", ratio)
    return out.returncode, json.loads(out.stdout)

def coeff(values, at):
    return sum(Q(v) * at**i for i, v in enumerate(values))

def eval_ratio(pair, at):
    return coeff(pair["num"], at) / coeff(pair["den"], at)

print("Python", sys.version.split()[0])
print("demo exit", run("ledger.py", "demo").returncode)
with TemporaryDirectory() as tmp:
    f = Path(tmp, "report.json")
    raw = run("ledger.py", "solve", "(n+1)^2/n", "--range", "1", "7", "--first", "1")
    f.write_text(raw.stdout)
    verifier = run("-S", "verify.py", str(f))
    print("new factorial report, sum, reopened with python -S:", json.loads(raw.stdout)["interval"]["direct_sum"], verifier.returncode, verifier.stdout.strip())

# Use F(n)=1/(n^2+s), T=F(n+1)-F(n); then the interval sum is pre-known.
for s in (1, 2, 5, 7, 11):
    ratio = f"(2*n+3)*(n^2+{s})/((2*n+1)*((n+2)^2+{s}))"
    F = lambda k: Q(1, k*k+s)
    code, report = record(ratio, str(F(3)-F(2)))
    assert code == 0 and report["status"] == "certified"
    assert Q(report["interval"]["endpoint_sum"]) == F(8)-F(2)
    a, b = report["proof"]["ratio"], report["proof"]["multiplier"]
    for x in (Q(2, 3), Q(5, 4), Q(9, 2)):
        assert eval_ratio(a, x) * eval_ratio(b, x+1) - eval_ratio(b, x) == 1
print("5 rational telescopers; endpoint sums and 15 off-grid identity evaluations agree")
# A single finite pole orbit with a lone pole of order m cannot be a rational difference.
for h, m in itertools.product((1, 2, 4), (1, 2, 3)):
    code, report = record(f"((n+{h})/(n+{h+1}))^{m}", str(Q(1, (2+h)**m)))
    assert code == 0 and report["status"] == "no_solution"
    assert Q(report["interval"]["direct_sum"]) == sum(Q(1, (i+h)**m) for i in range(2, 8))
print("9 isolated-pole negatives agree with the pole-orbit argument and direct fractions")
for k in (65, 66, 1000):
    code, rep = record(f"n/(n+{k})", lower=1, upper=3)
    x = -Q(1, k-1)
    assert all(n*x - (n+k-1)*x == 1 for n in (-5, 0, 7))
    print("shift", k, "actual", code, rep["status"], "degree-zero X", str(x), "expected interval", 1+Q(1,k+1)+Q(2,(k+1)*(k+2)))
for args in [("-2/3", "--range", "0", "4", "--first", "1"), ("2", "--range", "0", "2", "--first", "-1/2")]:
    res = run("ledger.py", "solve", *args)
    print("natural solve arguments", list(args), "exit", res.returncode, (res.stderr.splitlines() or [res.stdout[:120]])[-1])
