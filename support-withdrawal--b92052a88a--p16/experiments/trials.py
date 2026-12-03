"""Seeded differential checks and cost measurements under docs/protocol.md."""
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Engine


def check_proof(machine, explanation):
    target = explanation["fact"]
    supported = explanation["direct"]
    for choice in explanation["alternatives"]:
        if choice["state"] != "grounded":
            continue
        rule = machine.rules[choice["rule"]]
        assert rule.id in machine.enabled and rule.head == target
        proof = choice["proof"]
        assert target not in proof
        reachable = set()
        while True:
            new = set()
            for term, node in proof.items():
                if "root" in node:
                    assert node == {"root": True} and term in machine.roots
                    new.add(term)
                else:
                    parent = machine.rules[node["rule"]]
                    assert parent.id in machine.enabled and parent.head == term
                    assert set(node["premises"]) == parent.body
                    if parent.body <= reachable:
                        new.add(term)
            if new <= reachable:
                break
            reachable.update(new)
        assert set(proof) == reachable and rule.body <= reachable
        supported = True
    assert supported == (target in machine.truth)


def random_rows():
    for seed in range(30):
        rng = random.Random(seed)
        symbols = list("abcdefghijkl")
        rules = [{"id": str(i), "if": rng.sample(symbols, rng.randint(1, 3)),
                  "then": rng.choice(symbols)} for i in range(20)]
        m = Engine({"roots": rng.sample(symbols, 4), "rules": rules})
        for step in range(1, 61):
            op = rng.choice(["add", "withdraw", "disable", "enable"])
            target = rng.choice(symbols if op in ("add", "withdraw") else [r["id"] for r in rules])
            row = m.step([op, target])
            full = m.audit()
            for term in symbols:
                check_proof(m, m.explain(term))
            yield [seed, step, op, target, "".join(sorted(m.truth)), row["local_rule_visits"], full]


def cost_rows():
    for kind in ("chains", "fanout"):
        rules, roots = [], []
        for component in range(32):
            root = f"root{component}" if kind == "chains" else "root0"
            roots.append(root)
            previous = root
            for j in range(8):
                head = f"{component}.{j}"
                rules.append({"id": head, "if": [previous], "then": head})
                if kind == "chains":
                    previous = head
        model = {"roots": sorted(set(roots)), "rules": rules}
        machine = Engine(model)
        row = machine.step(["withdraw", "root0"])
        scratch = Engine(dict(model, roots=sorted(machine.roots)))
        assert machine.truth == scratch.truth
        yield [kind, len(rules), len(row["withdrawn"]), row["local_rule_visits"],
               scratch.visits, machine.audit()]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if sys.argv[1:] == ["cost"]:
        writer.writerow(["case", "rules", "withdrawn", "local_visits", "fresh_indexed_visits",
                         "full_scan_visits"])
        writer.writerows(cost_rows())
    else:
        writer.writerow(["seed", "step", "op", "target", "closure", "local_visits", "full_scan_visits"])
        writer.writerows(random_rows())
