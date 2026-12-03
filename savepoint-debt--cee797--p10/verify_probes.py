"""Regression suite for field tampering and behaviorally observable savepoint stacks."""
from collections import Counter
from copy import deepcopy
import json
from itertools import product
from pathlib import Path
import sqlite3

from ledger import replay
from migration import parse
from review_regression import experiment
from sqlite_oracle import compare
from verify import generate

HERE = Path(__file__).resolve().parent


def checked(document, selected):
    schema, ops = parse(document)
    model = replay(schema, ops)
    result = compare(schema, ops, model["steps"], first_failure=model["first_failure"], probe_steps=selected)
    assert not result["differences"], (document, result["differences"])
    return result["savepoint_probes"]


def fixed():
    doc = json.loads((HERE / "samples/shadow.json").read_text())
    doc["schema"] = {"parent": {"table": "_LEDGER_PROBE", "key": "rowid"},
                     "child": {"table": "_ledger_probe_", "key": "id", "reference": "p"}}
    expected = [
        [1], [1], [1, 3], [1, 3], [1, 3, 5], [1, 3, 5], [1, 3], [1, 3],
        [1], [1, 10], [1, 10], [1, 10], [1, 10], [],
    ]
    probes = checked(doc, range(1, 15))
    assert [[frame["created_at"] for frame in p["frames"]] for p in probes] == expected
    inner = next(p for p in probes[5]["name_probes"] if p["lookup"] == "EDIT")
    first, second, exhausted = inner["attempts"]
    assert first["rollback_to"]["children"] == [[-4, 77]] and first["restored_creation_step"] == 3
    assert first["release"]["in_transaction"] and second["restored_creation_step"] == 1
    assert second["rollback_to"]["children"] == [] and not second["release"]["in_transaction"]
    assert exhausted["rollback_to"]["error"]["message"].startswith("no such savepoint:")
    # A BEGIN-created transaction must remain open after peeling its last named frame.
    doc = {"operations": [{"op": "begin"}, {"op": "savepoint", "name": "A"},
                          {"op": "savepoint", "name": "a"}, {"op": "savepoint", "name": "A"},
                          {"op": "commit"}]}
    explicit = checked(doc, [1, 4, 5])
    assert [f["created_at"] for f in explicit[1]["frames"]] == [2, 3, 4]
    peeled = explicit[1]["name_probes"][0]["attempts"]
    assert [w["restored_creation_step"] for w in peeled if "release" in w] == [4, 3, 2]
    assert peeled[-2]["release"]["in_transaction"]
    assert not explicit[2]["frames"]
    return {"shadow_expected_creation_steps": expected, "explicit_begin_duplicate_peel_order": [4, 3, 2]}


def mutations():
    standard = experiment()
    assert "savepoints" in standard["coverage"]["unverified"]
    assert {d["field"] for d in standard["differences"]} == {"can_continue_in_transaction", "transaction_origin"}
    probed = experiment(True)
    assert {d["field"] for d in probed["differences"]} == set(probed["injected"])

    # Distinguish reordering, merging case variants and losing a duplicate at a particular step.
    document = {"operations": [{"op": "savepoint", "name": name} for name in ("S", "edit", "s")]}
    schema, ops = parse(document)
    baseline = replay(schema, ops)
    cases = {"reverse_order": ["s", "edit", "S"], "drop_outer_duplicate": ["edit", "s"],
             "change_original_case": ["S", "edit", "S"], "invent_frame": ["S", "edit", "s", "unknown"]}
    for wrong in cases.values():
        steps = deepcopy(baseline["steps"])
        steps[-1]["savepoints"] = wrong
        result = compare(schema, ops, steps, probe_steps=[3])
        assert [(d["step"], d["field"]) for d in result["differences"]] == [(3, "savepoints")]
    steps = replay(schema, ops)["steps"]
    steps[-1]["operation"]["name"] = "rewritten"
    ref = compare(schema, ops, steps)
    assert [d["field"] for d in ref["differences"]] == ["operation"]
    # Validate the summary against actual SQLite even if the supplied steps are correct.
    err = compare(schema, ops, baseline["steps"], first_failure={"step": 1, "code": "bogus"})
    assert [d["field"] for d in err["differences"]] == ["first_failure"]
    return {"reviewer_case_unprobed": [d["field"] for d in standard["differences"]],
            "reviewer_case_probed": [d["field"] for d in probed["differences"]],
            "stack_mutants_detected": list(cases), "corrupt_summary_detected": True}


def random_witnesses():
    totals = Counter()
    for timing, delete, update in product(("immediate", "deferred"), ("NO ACTION", "RESTRICT"), ("NO ACTION", "RESTRICT")):
        for seed in range(8):
            doc = {"schema": {"timing": timing, "on_delete": delete, "on_update": update},
                   "operations": generate(seed, 40)}
            probes = checked(doc, [5, 11, 20, 29, 40])
            totals["scenarios"] += 1
            totals["probed_prefixes"] += len(probes)
            for p in probes:
                totals["instrumented_branches"] += p["replay_branches"]
                totals["recovered_frames"] += len(p["frames"])
                for witness in p["name_probes"]:
                    for attempt in witness["attempts"]:
                        totals["rollback_to_statements"] += 1
                        totals["release_statements"] += int("release" in attempt)
    return dict(totals)


if __name__ == "__main__":
    print(json.dumps({"sqlite_version": sqlite3.sqlite_version, "fixed": fixed(),
                      "mutations": mutations(), "seeded_probe_results": random_witnesses(),
                      "differences_on_unmodified_traces": 0}, indent=2))
