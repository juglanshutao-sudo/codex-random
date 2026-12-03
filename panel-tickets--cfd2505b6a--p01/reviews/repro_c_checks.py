"""Independent review C. Run from the checked-out project root."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction as F
from itertools import combinations, product
from pathlib import Path


def cli(*args):
    return subprocess.run([sys.executable, *map(str, args)], text=True, capture_output=True)


def main():
    rows = list(csv.DictReader(Path("evidence/graphs.csv").open()))
    counts = Counter()
    references = {}
    for row in rows:
        budget = int(row["budget"])
        mask = int(row["mask"])
        edges = [edge for i, edge in enumerate(combinations("ABCD", 2)) if mask & (1 << i)]
        assert row["allowed"].split() == ["".join(edge) for edge in edges]
        best = max(min(Counter(person for edge in book for person in edge)[p] for p in "ABCD")
                   for book in product(edges, repeat=budget))
        actual = F(best, budget)
        uniform = min(F(sum(p in edge for edge in edges),len(edges)) for p in "ABCD")
        assert (actual, uniform) == (F(row["optimal"]), F(row["uniform"]))
        counts["better"] += actual > uniform
        counts["worse"] += actual < uniform
        counts["repair_loss"] += actual > F(row["repaired"])
        counts["ordered"] += len(edges) ** budget
        references[mask,budget] = actual
    assert len(references) == len(rows) == 252
    counts["decreases"] = sum(references[m,b+1] < references[m,b] for m in range(1,64) for b in (1,2,3))
    print("Enumerated", dict(counts))
    case = Path("examples/impossible.json")
    clean = json.loads(cli("panel.py", case, "--json").stdout)
    assert clean["status"] == "infeasible" and "optimal" not in clean
    forged = dict(clean, budget=0, optimal={"minimum":"1", "marginals":{p:"1" for p in clean["ids"]}})
    with tempfile.TemporaryDirectory() as tmp:
        cert = Path(tmp)/"contradiction.json"
        cert.write_text(json.dumps(forged))
        decision = cli("verify.py", case, cert)
        print("Infeasible contradictory certificate", decision.returncode, (decision.stdout+decision.stderr).strip())


if __name__ == "__main__":
    main()
