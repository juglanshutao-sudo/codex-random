"""Replay V1 review findings. Run from any directory with plain CPython 3.12."""
from decimal import Decimal
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import subprocess
import sys


def read_ratio(token):
    parts = [int(Decimal(part)) for part in token.split("/")]
    return F(*parts)


def large_report_check():
    script = Path(__file__).with_name("last_success.py")
    denominator = 10**50 + 1
    n, p = 90, F(1, denominator)
    run = subprocess.run([sys.executable, "-B", str(script), str(n), str(p), "0"],
                         capture_output=True, check=True)
    assert not run.stderr
    lines = run.stdout.decode("ascii").splitlines()
    assert len(lines) == 6 + n
    # The sum of all odds is below one, so all 90 dates are eligible. The
    # independent trial wins exactly when there is a single success.
    expected = n * p * (1 - p)**(n - 1)
    optimum = read_ratio(lines[1].split()[0].split("=")[1])
    baseline = read_ratio(lines[2].split()[1].split("=")[1])
    assert optimum == baseline == expected
    for i, row in enumerate(lines[6:], 1):
        time, stop, wait, action, odds_action = row.split()
        future = n - i
        assert int(time) == i and action == odds_action == "stop"
        assert read_ratio(stop) == (1 - p)**future
        expected_wait = future * p * (1 - p)**(future - 1) if future else F(0)
        assert read_ratio(wait) == expected_wait
    print(f"large_input: N={n} p={p} rho=0 exit={run.returncode} "
          f"stdout_bytes={len(run.stdout)} complete_rows={n} stderr_bytes={len(run.stderr)}")
    print("closed_form_optimum=N*p*(1-p)^(N-1), all row numerators/denominators verified")


def history_example(label, paths):
    """Unconditional mass units, each admissible path has the same weight."""
    def history_rule(path):
        if path[:2] == "11":
            return 2
        return 3 if path[2] == "1" else 0

    def tree_value(prefix):
        if len(prefix) == 3:
            return int(prefix in paths and prefix.endswith("1"))
        stopping = int(prefix.endswith("1") and prefix.ljust(3, "0") in paths)
        return max(stopping, tree_value(prefix + "0") + tree_value(prefix + "1"))

    denominator = len(paths)
    marginals = [F(sum(p[i] == "1" for p in paths), denominator) for i in range(3)]
    pairs = [F(sum(p[i:i+2] == "11" for p in paths), denominator) for i in range(2)]
    wins = [history_rule(p) > 0 and history_rule(p) == p.rfind("1")+1 for p in paths]
    realized = F(sum(wins), denominator)
    best = F(tree_value(""), denominator)
    assert marginals == [F(1, 2)] * 3 and pairs == [F(1, 4)] * 2
    assert realized == best == (F(1, 2) if label == "iid" else F(3, 4))
    print(f"{label}: paths={','.join(paths)} marginals=1/2,1/2,1/2 "
          f"adjacent_P11=1/4,1/4 path_wins={','.join(str(int(w)) for w in wins)} "
          f"history_rule={realized} history_optimum={best}")


if __name__ == "__main__":
    large_report_check()
    history_example("parity", ["000", "011", "101", "110"])
    history_example("iid", ["".join(bits) for bits in product("01", repeat=3)])
