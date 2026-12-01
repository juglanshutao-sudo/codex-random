"""Rebuild demo artifacts and cross-check the indexed resolver with an all-pairs oracle."""
from datetime import date, timedelta
from pathlib import Path
import random
import subprocess
import sys

from journal import reconcile

BASE = Path(__file__).resolve().parent


def check_artifacts():
    for name, options in [("payday.txt", []), ("replayed.json", [
            "--decisions", "examples/payday-decisions.json", "--format", "json"])]:
        output = subprocess.check_output([sys.executable, "-B", "journal.py",
                                         "examples/payday.qif", *options], cwd=BASE)
        assert output == (BASE / "evidence" / name).read_bytes(), name


def transactions(rows):
    result = []
    for i, (account, target, amount, day) in enumerate(rows, 1):
        result.append({"id":f"T{i}", "date":date.fromordinal(day).isoformat(), "payee":"x",
                       "account":account,"split":False,"difference_cents":0,
                       "allocations":[{"line":i,"target":target,"amount_cents":amount}]})
    return result


def oracle_checks():
    checked = 0
    for seed in range(32):
        rng = random.Random(seed)
        rows = []
        for _ in range(64):
            a,b = rng.sample(("Bank", "Cash", "Card"), 2)
            day = (date(2025, 4, 1) + timedelta(days=rng.randrange(8))).toordinal()
            rows.append((a,b,rng.choice((-21,-7,7,21)),day))
        days = seed % 5
        direct = [[j for j,(b,a,amt,d) in enumerate(rows)
                   if account == a and target == b and amount == -amt and abs(day-d) <= days]
                  for account,target,amount,day in rows]
        observed = reconcile(transactions(rows),days)
        for i, leg in enumerate(observed["transfers"]):
            want = direct[i]
            status = "unmatched"
            if want:
                status = "matched" if len(want) == 1 and len(direct[want[0]]) == 1 else "ambiguous"
            assert leg["candidate_count"] == len(want) and leg["status"] == status, (seed,i)
            if len(want) <= 20:
                assert set(leg["candidates"]) == {f"T{j + 1}.1" for j in want}
        checked += len(rows)
    return checked


def collision_check():
    day = date(2025, 1, 1).toordinal()
    rows = [("X","Y",-1075,day)] * 2000 + [("Y","X",1075,day)] * 2000
    r = reconcile(transactions(rows),0)
    assert r["summary"]["ambiguous_legs"] == 4000 and not r["pairs"]
    assert all(leg["candidate_count"] == 2000 and len(leg["candidates"]) == 20
               for leg in r["transfers"])
    return 4000 * 2000


if __name__ == "__main__":
    check_artifacts()
    print("Demo text and replayed JSON reproduced byte-for-byte.")
    print(f"{oracle_checks()} independently enumerated leg results matched across 32 seeds.")
    print(f"{collision_check():,} directional candidates accounted for; 20 examples per leg; 0 false pairs.")
