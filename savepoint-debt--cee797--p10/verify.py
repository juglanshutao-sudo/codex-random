"""Hand witnesses, a matched policy panel, and deterministic SQLite differential trials."""
import argparse
import itertools
import json
import random
from collections import Counter
from pathlib import Path

from ledger import replay
from migration import InputError, parse
from sqlite_oracle import compare

HERE = Path(__file__).resolve().parent


def observed(document):
    schema, operations = parse(document)
    model = replay(schema, operations)
    raw = compare(schema, operations, model["steps"], first_failure=model["first_failure"])
    if raw["differences"]:
        raise AssertionError(json.dumps({"scenario": document, "differences": raw["differences"]}))
    return model, raw


def hand_witnesses():
    r, _ = observed(json.loads((HERE / "samples/repair.json").read_text()))
    assert r["first_failure"] == {"step": 6, "operation": {"op": "commit"},
                                  "code": "foreign_key", "boundary": "commit"}
    assert r["steps"][4]["violations"] == [{"child_id": 1, "missing_parent": 9}]
    assert r["steps"][5]["can_continue_in_transaction"] and r["steps"][7]["parents"] == [9]
    assert r["steps"][9]["error"]["boundary"] == "parent_action"
    assert r["steps"][9]["parents"] == [9] and r["steps"][10]["parents"] == []
    assert r["steps"][12]["children"] == [[1, None], [2, None]] and not r["steps"][12]["in_transaction"]

    s, _ = observed(json.loads((HERE / "samples/shadow.json").read_text()))
    assert s["steps"][6]["savepoints"] == ["Edit", "EDIT"]
    assert s["steps"][6]["children"] == [[-4, 77]] and s["steps"][6]["parents"] == []
    assert s["steps"][7]["error"]["code"] == "unknown_savepoint"
    assert s["steps"][8]["ok"] and s["steps"][8]["savepoints"] == ["Edit"]
    assert s["steps"][10]["error"]["boundary"] == "outer_release"
    assert s["steps"][10]["savepoints"] == ["Edit", "repair"] and s["steps"][11]["ok"]
    assert s["steps"][13]["ok"] and s["steps"][13]["savepoints"] == []

    ops = [
        {"op": "insert_parent", "id": 1}, {"op": "begin"}, {"op": "savepoint", "name": "one"},
        {"op": "insert_child", "id": 6, "parent": 9}, {"op": "commit"},
        {"op": "rollback_to", "name": "one"}, {"op": "insert_parent", "id": 2},
        {"op": "rollback_to", "name": "one"}, {"op": "release", "name": "one"}, {"op": "rollback"},
    ]
    b, _ = observed({"operations": ops})
    assert b["steps"][4]["savepoints"] == ["one"] and b["steps"][4]["error"]["boundary"] == "commit"
    assert b["steps"][5]["children"] == [] and b["steps"][7]["parents"] == [1]
    assert b["steps"][8]["in_transaction"] and b["steps"][9]["parents"] == [1]

    limits = [-(2**63), 2**63-1]
    ops = [{"op": "insert_parent", "id": v} for v in limits] + [
        {"op": "insert_child", "id": 0, "parent": limits[0]},
        {"op": "update_parent", "id": limits[0], "new_id": limits[1]},
        {"op": "update_parent", "id": limits[0], "new_id": limits[0]},
        {"op": "insert_child", "id": 0, "parent": 17}, {"op": "delete_child", "id": -3},
        {"op": "begin"}, {"op": "delete_parent", "id": limits[0]}, {"op": "commit"}]
    m, _ = observed({"schema": {"timing": "immediate", "on_update": "RESTRICT"}, "operations": ops})
    assert m["steps"][3]["error"]["code"] == m["steps"][5]["error"]["code"] == "primary_key"
    assert m["steps"][4]["ok"] and m["steps"][6]["ok"]
    assert m["steps"][8]["error"]["boundary"] == "statement_end" and m["steps"][9]["parents"] == limits

    # Keyword/rowid-shaped identifiers are ordinary quoted identifiers in the emitted SQL.
    observed({"schema": {"parent": {"table": "select", "key": "rowid"},
                         "child": {"table": "from", "key": "oid", "reference": "_rowid_"}},
              "operations": [{"op": "begin"}, {"op": "insert_child", "id": -1, "parent": 5}, {"op": "commit"}]})
    return {"repair": 13, "shadow": 14, "failed_commit_with_open_savepoint": len(b["steps"]),
            "keys_atomicity": len(m["steps"]), "quoted_tables": 3}


def invalid_inputs():
    invalid = [
        {}, {"operations": {}}, {"schema": None, "operations": []},
        {"schema": {"timing": "pending"}, "operations": []},
        {"schema": {"on_update": "CASCADE"}, "operations": []},
        {"schema": {"parent": None}, "operations": []},
        {"schema": {"parent": {"table": "CHILD", "key": "id"}}, "operations": []},
        {"schema": {"child": {"table": "sqlite_temp", "key": "id", "reference": "p"}}, "operations": []},
        {"schema": {"child": {"table": "detail", "key": "id", "reference": "ID"}}, "operations": []},
        {"operations": [{"op": "select"}]}, {"operations": [{"op": "begin", "typo": 9}]},
        {"operations": [{"op": "insert_parent", "id": True}]},
        {"operations": [{"op": "update_child", "id": 0}]},
        {"operations": [{"op": "insert_child", "id": 0, "parent": 1.5}]},
        {"operations": [{"op": "insert_parent", "id": 2**63}]},
        {"operations": [{"op": "insert_parent", "id": -(2**63)-1}]},
        {"operations": [{"op": "savepoint", "name": "x-y"}]},
    ]
    for doc in invalid:
        try:
            parse(doc)
        except InputError:
            continue
        raise AssertionError(f"unexpectedly accepted: {doc}")
    return len(invalid)


def matched_panel():
    result = []
    for timing, action, tx, event in itertools.product(
            ("immediate", "deferred"), ("NO ACTION", "RESTRICT"), (False, True),
            ("insert_child", "delete_parent", "update_parent")):
        ops = [{"op": "insert_parent", "id": 1}, {"op": "insert_child", "id": 1, "parent": 1}]
        if tx:
            ops.append({"op": "begin"})
        mutations = {"insert_child": {"op": "insert_child", "id": 2, "parent": 9},
                     "delete_parent": {"op": "delete_parent", "id": 1},
                     "update_parent": {"op": "update_parent", "id": 1, "new_id": 9}}
        ops.append(mutations[event])
        event_index = len(ops) - 1
        if tx:
            ops.append({"op": "commit"})
        document = {"schema": {"timing": timing, "on_update": action, "on_delete": action}, "operations": ops}
        model, raw = observed(document)
        result.append({"timing": timing, "action": action, "explicit_transaction": tx, "event": event,
                       "mutation_observation": raw["sqlite_steps"][event_index],
                       "commit_observation": raw["sqlite_steps"][-1] if tx else None,
                       "first_failure": model["first_failure"]})
    return result


def generate(seed, length):
    rng = random.Random(seed)
    ops = []
    verbs = ("begin", "commit", "rollback", "savepoint", "rollback_to", "release",
             "insert_parent", "delete_parent", "update_parent", "insert_child", "delete_child", "update_child")
    for verb in rng.choices(verbs, weights=(2, 3, 2, 5, 3, 3, 5, 3, 4, 6, 3, 5), k=length):
        item = {"op": verb}
        if verb in ("savepoint", "rollback_to", "release"):
            item["name"] = rng.choice(("a", "A", "b", "c"))
        elif verb not in ("begin", "commit", "rollback"):
            item["id"] = rng.randint(-2, 3)
            if verb == "update_parent":
                item["new_id"] = rng.randint(-2, 3)
            if verb in ("insert_child", "update_child"):
                item["parent"] = rng.choice((None, -2, -1, 0, 1, 2, 3))
        ops.append(item)
    return ops


def random_trials():
    matrix = []
    for timing, deletion, update in itertools.product(("deferred", "immediate"),
                                                       ("NO ACTION", "RESTRICT"), ("NO ACTION", "RESTRICT")):
        tally = Counter()
        for seed in range(32):
            doc = {"schema": {"timing": timing, "on_delete": deletion, "on_update": update},
                   "operations": generate(seed, 75)}
            model, _ = observed(doc)
            tally.update("ok" if s["ok"] else s["error"]["boundary"] for s in model["steps"])
        matrix.append({"timing": timing, "on_delete": deletion, "on_update": update, "counts": dict(tally)})
    return matrix


def main():
    import sqlite3
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel-output", help="write the 24 matched experiments with raw SQL observations")
    args = parser.parse_args()
    hand = hand_witnesses()
    invalid = invalid_inputs()
    panel = matched_panel()
    trials = random_trials()
    if args.panel_output:
        Path(args.panel_output).write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
    result = {"sqlite_version": sqlite3.sqlite_version, "hand_witness_steps": hand, "invalid_inputs": invalid,
              "matched_panel_cases": len(panel), "random_seed_range_inclusive": [0, 31],
              "random_trials": 32 * 8, "steps_per_trial": 75,
              "random_steps": sum(sum(row["counts"].values()) for row in trials),
              "differences": 0, "random_results_by_policy": trials}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
