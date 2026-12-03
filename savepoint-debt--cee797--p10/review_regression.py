"""Inject the independent reviewer's three incorrect fields into a two-savepoint trace."""
import argparse
import json

from ledger import replay
from migration import parse
from sqlite_oracle import compare


def experiment(probe=False):
    doc = {"operations": [{"op": "savepoint", "name": "stage"}, {"op": "savepoint", "name": "edit"}]}
    schema, ops = parse(doc)
    steps = replay(schema, ops)["steps"]
    changes = {"savepoints": ["bogus"], "transaction_origin": "begin", "can_continue_in_transaction": False}
    truth = {key: steps[-1][key] for key in changes}
    steps[-1].update(changes)
    result = compare(schema, ops, steps, **({"probe_steps": {2}} if probe else {}))
    return {"input": doc, "last_step_observed_before_injection": truth, "injected": changes,
            "sqlite_version": result["sqlite_version"], "differences": result["differences"],
            "coverage": result.get("coverage"), "probes": result.get("savepoint_probes", [])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", action="store_true")
    args = parser.parse_args()
    print(json.dumps(experiment(args.probe), indent=2))
