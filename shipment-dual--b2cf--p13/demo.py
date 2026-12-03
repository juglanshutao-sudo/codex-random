"""Print the two handoff ledgers and replay their bounds using the contract."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def replay(name):
    path = ROOT / "examples" / (name + ".json")
    network = json.loads(path.read_text(encoding="utf-8"))
    proof = subprocess.check_output([sys.executable, "-B", ROOT / "ship.py", path])
    audit = json.loads(subprocess.check_output(
        [sys.executable, "-B", ROOT / "verify.py", path, "-", "--details"], input=proof))
    print(f"[{name}]")
    price = {}
    node_terms = []
    for row in audit["node_ledger"]:
        node = row["node"]
        price[node] = row["potential"]
        supply = network["supplies"][node]
        term = -price[node] * supply
        if row["supply"] != supply or term != row["dual_contribution"]:
            raise ValueError(f"{node}: node ledger mismatch")
        print(f"  node {node:14} -({price[node]}) × ({supply}) = {term}")
        node_terms.append(term)

    contract = {a["id"]: a for a in network["arcs"]}
    arc_terms = []
    line_costs = []
    for row in audit["ledger"]:
        a = contract[row["arc"]]
        r = a["cost"] + price[a["from"]] - price[a["to"]]
        term = min(a["lower"] * r, a["upper"] * r)
        paid = row["flow"] * a["cost"]
        if (r, term, paid) != (row["reduced_cost"], row["dual_contribution"], row["line_cost"]):
            raise ValueError(f"{a['id']}: arc ledger mismatch")
        print(f"  arc  {a['id']:14} r={r:3}  [{a['lower']},{a['upper']}]"
              f"  {row['bound_used']:5}  dual={term:3}  paid={paid:3}")
        arc_terms.append(term)
        line_costs.append(paid)
    n, e, cost = sum(node_terms), sum(arc_terms), sum(line_costs)
    if (n, e, n + e, cost) != (audit["node_subtotal"], audit["arc_subtotal"],
                                audit["dual_bound"], audit["cost"]) or n + e != cost:
        raise ValueError("subtotals did not reconcile")
    print(f"  nodes {n} + arcs {e} = lower bound {n + e} | paid {cost} | gap {cost - n - e}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("example", nargs="?", choices=["harbor", "rebate"])
    args = parser.parse_args()
    for example in [args.example] if args.example else ["harbor", "rebate"]:
        replay(example)
