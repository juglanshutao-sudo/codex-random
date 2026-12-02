"""Reexecute certificate claims and audit final neighbors, without search.

This is a certificate checker, not an independent implementation of the wire
protocol. The separate exhaustive black-box test auditor imports no product
module. Hashes alone never establish failure preservation or minimality here.
"""
from pathlib import Path

from .bundle import load_bundle, read_json
from .config import CourierError
from .faults import ReplayError
from .oracle import digest
from .witness import NEIGHBORHOOD, execute, parse_witness, replay_original, same


def _require(condition, message):
    if not condition:
        raise ReplayError("reduction certificate: " + message)


def _saved(directory, witness, result, entry):
    manifest, payload, _ = load_bundle(directory)
    _require(payload == witness.payload, "saved bundle input differs from witness")
    _require(same(manifest.get("config"), witness.config.to_dict()), "saved bundle config differs")
    _require(same(manifest.get("files"), entry["fingerprint"]["files"]), "saved bundle wire/event/output fingerprint differs")
    _require(same(manifest.get("stats"), result.stats), "saved bundle stats differ from fresh execution")


def verify_reduction(directory, max_runs=100, external_witness=None):
    if type(max_runs) is not int or not 0 <= max_runs <= 10000:
        raise CourierError("verification max-runs must be an integer in [0, 10000]")
    directory = Path(directory)
    raw = (directory / "witness.json").read_bytes()
    if external_witness is not None:
        # Canonical value equality allows harmless JSON whitespace changes,
        # while still anchoring the exact edited selection and immutable data.
        _require(same(read_json(external_witness), read_json(directory / "witness.json")), "external witness anchor differs")
    witness = parse_witness(read_json(directory / "witness.json"))
    cert = read_json(directory / "certificate.json")
    fields = {"schema", "software_version", "witness_sha256", "binding_sha256", "input_sha256", "config_sha256",
              "target", "neighborhood", "max_runs", "runs_used", "evaluations", "initial_selected",
              "best_selected", "best_run", "neighbors", "status", "reason", "global_minimum_claimed"}
    _require(isinstance(cert, dict) and set(cert) == fields, "invalid field inventory")
    _require(cert["schema"] == "window-courier-reduction-v1", "unsupported schema")
    _require(cert["witness_sha256"] == digest(raw), "witness snapshot hash mismatch")
    for name in ("binding_sha256", "input_sha256", "config_sha256", "target"):
        _require(same(cert[name], witness.spec[name]), f"{name} differs from witness")
    _require(cert["neighborhood"] == NEIGHBORHOOD, "unsupported deletion neighborhood")
    _require(cert["global_minimum_claimed"] is False, "global minimum is not certified")
    _require(cert["status"] in {"one_minimal", "unknown", "not_target"}, "unsupported status")
    _require(type(cert["max_runs"]) is int and 0 <= cert["max_runs"] <= 10000, "invalid original budget")
    _require(type(cert["runs_used"]) is int and 0 <= cert["runs_used"] <= cert["max_runs"], "invalid run count")
    ledger = cert["evaluations"]
    _require(isinstance(ledger, list) and len(ledger) == cert["runs_used"], "ledger/run count differs")
    _require(same(cert["initial_selected"], witness.selection()), "initial selected set differs")
    initial = witness.selection()
    if cert["best_selected"] is not None:
        best = witness.selection(cert["best_selected"])
        _require(set(best) <= set(initial), "best set reenabled an initially disabled intervention")
    else:
        best = None
    _require(isinstance(cert["neighbors"], list), "neighbors must be an array")

    verified, executed = {}, 0

    def unknown(reason):
        return {"status": "unknown", "reason": reason, "certificate_status": cert["status"],
                "integrity_verified": False, "one_minimal_verified": False,
                "runs_executed": executed, "max_runs": max_runs,
                "verified_evaluations": len(verified)}

    if max_runs == 0:
        return unknown("verification_run_budget")
    baseline_result, baseline_record = replay_original(witness)
    executed += 1
    if ledger:
        expected = dict(run=1, kind="baseline", **baseline_record)
        _require(same(ledger[0], expected), "original replay observation/fingerprint differs")
        verified[1] = (baseline_result, expected)
        _saved(directory / "original", witness, baseline_result, expected)
    else:
        _require(cert["max_runs"] == 0, "nonzero search budget omitted original replay")

    selected_runs = {}
    for number, claimed in enumerate(ledger[1:], 2):
        _require(isinstance(claimed, dict) and claimed.get("kind") == "candidate", "invalid candidate entry")
        selected = witness.selection(claimed.get("selected"))
        _require(set(selected) <= set(initial), "candidate reenabled an initially disabled intervention")
        _require(tuple(selected) not in selected_runs, "duplicate candidate execution in ledger")
        if number == 2:
            _require(selected == initial, "first candidate is not the initial selected set")
        if executed >= max_runs:
            return unknown("verification_run_budget")
        result, record = execute(witness, selected)
        executed += 1
        expected = dict(run=number, kind="candidate", **record)
        _require(same(claimed, expected), f"fresh wire execution/observation differs at run {number}")
        verified[number] = (result, expected)
        selected_runs[tuple(selected)] = number
        if number == 2:
            _saved(directory / "initial", witness, result, expected)

    initial_entry = verified.get(2, (None, None))[1]
    if best is None:
        _require(cert["best_run"] is None and cert["neighbors"] == [], "best/neighbor claims lack a best witness")
        _require(initial_entry is None or initial_entry["observation"]["outcome"] != "target_failure", "initial failing witness was discarded")
        expected_status = ("not_target" if initial_entry is not None and initial_entry["observation"]["outcome"] in
                           {"pass", "different_failure"} else "unknown")
        _require(cert["status"] == expected_status, "status differs from actual initial outcome")
    else:
        _require(type(cert["best_run"]) is int and cert["best_run"] in verified, "best execution is missing")
        result, entry = verified[cert["best_run"]]
        _require(entry.get("selected") == best and entry["observation"]["outcome"] == "target_failure", "best is not the exact bound failure")
        _saved(directory / "best", witness, result, entry)
        _require(len(cert["neighbors"]) == len(best), "final neighbor coverage is incomplete")
        all_known = True
        for removed, claimed in zip(best, cert["neighbors"]):
            selected = [item for item in best if item != removed]
            run = selected_runs.get(tuple(selected))
            if run is None:
                expected = {"removed": removed, "selected": selected, "run": None,
                            "outcome": "unknown", "reason": "reducer_run_budget"}
                all_known = False
            else:
                observation = verified[run][1]["observation"]
                expected = {"removed": removed, "selected": selected, "run": run,
                            "outcome": observation["outcome"], "reason": observation["reason"]}
                if observation["outcome"] not in {"pass", "different_failure"}:
                    all_known = False
            _require(same(claimed, expected), f"final deletion neighbor differs for {removed}")
        if cert["status"] == "one_minimal":
            _require(all_known, "unknown or failing neighbor cannot support 1-minimality")
            _require(cert["reason"] is None, "completed certificate has an unexplained reason")
        else:
            _require(cert["status"] == "unknown", "reproduced best cannot have not_target status")

    return {"status": cert["status"], "reason": cert["reason"], "certificate_status": cert["status"],
            "integrity_verified": True, "one_minimal_verified": cert["status"] == "one_minimal",
            "runs_executed": executed, "max_runs": max_runs, "verified_evaluations": len(verified),
            "retained_interventions": len(best) if best is not None else None,
            "neighborhood": NEIGHBORHOOD, "target": witness.spec["target"], "global_minimum_claimed": False}
