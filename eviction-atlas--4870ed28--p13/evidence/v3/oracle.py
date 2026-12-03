"""Enumerate endpoint assignments before and after deleting each core edge."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from check import verify
from obstruction import check_core, extract
from place import place


def possible(edges):
    return any(len(set(ends)) == len(ends) for ends in product(*edges))


def run():
    cases = proofs = repairs = 0
    for slots in range(4):
        targets = list(product(range(slots), repeat=2))
        for size in range(slots + 2):
            for rows in product(targets, repeat=size):
                obj = {"slots": slots, "keys": [{"id": str(i), "at": list(edge)}
                                                 for i, edge in enumerate(rows)]}
                report = place(obj)
                verify(obj, report, "canonical")
                cases += 1
                if report["failure"] is None:
                    continue
                proof = extract(obj, report)
                check_core(obj, proof)
                edges = [rows[int(k)] for k in proof["keys"]]
                assert not possible(edges)
                proofs += 1
                for i in range(len(edges)):
                    assert possible(edges[:i] + edges[i+1:])
                    repairs += 1
    print(f"Canonical histories: {cases}")
    print(f"Validated and independently unplaceable cores: {proofs}")
    print(f"Feasible single-edge deletions: {repairs}")


if __name__ == "__main__":
    run()
