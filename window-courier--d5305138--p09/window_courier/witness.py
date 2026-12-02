"""Portable fixed-input witnesses and observable-wire guarded execution.

Original tx IDs name interventions; matching uses only exact wire bytes and
their occurrence. The callback is channel-only; endpoints still receive bytes.
"""
import base64
from copy import deepcopy
from dataclasses import dataclass
import os
from pathlib import Path
import tempfile

from . import __version__
from .bundle import bundle_bytes, canonical, json_bytes, load_bundle
from .config import Config, CourierError
from .faults import ReplayError, validate_copies
from .oracle import check, digest, first_mismatch
from .simulation import simulate
from .wire import decode

SCHEMA = "window-courier-witness-v1"
PREDICATE = "exact-completed-output-v1"
NEIGHBORHOOD = "remove-one-whole-intervention-to-clean-v1"
MAX_DECISIONS = 100000
MAX_INTERVENTIONS = 1024


def object_digest(value):
    return digest(canonical(value).encode("utf-8"))


def same(left, right):
    """Unlike Python equality, reject bool/integer substitutions in records."""
    return canonical(left) == canonical(right)


def binding(spec):
    return object_digest({k: v for k, v in spec.items() if k not in {"selected", "binding_sha256"}})


def write_json_new(path, value):
    """Complete JSON appears atomically; an existing target is never replaced."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise CourierError(f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(json_bytes(value))
        os.link(temporary, path)
    finally:
        os.unlink(temporary)


def signature(source, recovered):
    if source == recovered:
        return None
    mismatch = first_mismatch(source, recovered)
    category = ("length_shortfall" if len(recovered) < len(source) else
                "length_excess" if len(recovered) > len(source) else "byte_substitution")
    return {"predicate": PREDICATE, "failure_class": category,
            "input_bytes": len(source), "recovered_bytes": len(recovered),
            "recovered_sha256": digest(recovered), "first_mismatch": mismatch,
            "expected_byte": source[mismatch] if mismatch < len(source) else None,
            "actual_byte": recovered[mismatch] if mismatch < len(recovered) else None}


def observe(source, result, target):
    """Exact failure identity, with budget stops and inconsistent traces unknown."""
    report = check(source, result.recovered, result.events, result.stats)
    current = signature(source, result.recovered)
    reason = None
    if result.stats["termination"] != "drained":
        outcome, reason = "unknown", "simulation_" + result.stats["termination"]
    elif result.stats["protocol_complete"] is not True:
        outcome, reason = "unknown", "incomplete_closure"
    else:
        # Check delivery/closure structure independently of whether the bytes are
        # the desired source. This avoids mistaking a corrupt log for a witness.
        structural_stats = dict(result.stats, input_bytes=len(result.recovered))
        structural = check(result.recovered, result.recovered, result.events, structural_stats)
        if not structural["ok"]:
            outcome, reason = "unknown", "structural_oracle_failure"
        elif current is None:
            outcome = "pass"
        elif same(current, target):
            outcome = "target_failure"
        else:
            outcome = "different_failure"
    return {"outcome": outcome, "reason": reason, "signature": current,
            "termination": result.stats["termination"],
            "protocol_complete": result.stats["protocol_complete"],
            "oracle": report}


def fingerprint(payload, result):
    return {"files": {name: digest(data) for name, data in bundle_bytes(payload, result).items()},
            "stats_sha256": object_digest(result.stats)}


@dataclass
class Witness:
    spec: dict
    payload: bytes
    config: Config
    records: dict
    catalog: list

    @property
    def ids(self):
        return [row["id"] for row in self.catalog]

    def selection(self, selected=None):
        selected = self.spec["selected"] if selected is None else selected
        if not isinstance(selected, list) or any(not isinstance(x, str) for x in selected):
            raise CourierError("selected must be an array of intervention IDs")
        if len(set(selected)) != len(selected) or not set(selected) <= set(self.ids):
            raise CourierError("selected contains duplicate or unknown intervention IDs")
        if selected != sorted(selected):
            raise CourierError("selected IDs must be in canonical ascending order")
        return list(selected)


def parse_witness(spec):
    required = {"schema", "software_version", "input_b64", "input_sha256", "config_sha256",
                "baseline", "clean_copies", "target", "binding_sha256", "selected"}
    if not isinstance(spec, dict) or set(spec) != required or spec["schema"] != SCHEMA:
        raise CourierError("unsupported witness schema or field inventory")
    if not isinstance(spec["input_b64"], str):
        raise CourierError("witness input_b64 must be text")
    try:
        payload = base64.b64decode(spec["input_b64"], validate=True)
    except ValueError as exc:
        raise CourierError("witness payload is not strict base64") from exc
    if digest(payload) != spec["input_sha256"]:
        raise CourierError("witness input hash mismatch")
    if binding(spec) != spec["binding_sha256"]:
        raise CourierError("witness immutable binding mismatch; only selected may be edited")
    baseline = spec["baseline"]
    if not isinstance(baseline, dict) or set(baseline) != {"manifest", "decisions"}:
        raise CourierError("witness baseline must include manifest and complete decisions")
    manifest = baseline["manifest"]
    if not isinstance(manifest, dict) or manifest.get("schema") != "window-courier-run-v1":
        raise CourierError("invalid witness baseline manifest")
    config = Config.from_dict(manifest.get("config"))
    config.check_payload(payload)
    if object_digest(config.to_dict()) != spec["config_sha256"]:
        raise CourierError("witness configuration hash mismatch")
    clean = [{"delay": config.delay_min}]
    if not same(spec["clean_copies"], clean):
        raise CourierError("clean policy must be one intact copy at bound Config.delay_min")
    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != {"input.bin", "recovered.bin", "events.jsonl", "decisions.json"}:
        raise CourierError("invalid witness baseline file inventory")
    if files["input.bin"] != digest(payload):
        raise CourierError("baseline input hash differs from witness payload")
    decisions = baseline["decisions"]
    if not isinstance(decisions, list) or len(decisions) > MAX_DECISIONS:
        raise CourierError(f"witness requires at most {MAX_DECISIONS} baseline decisions")
    target = spec["target"]
    if not isinstance(target, dict) or set(target) != {"predicate", "failure_class", "input_bytes", "recovered_bytes",
            "recovered_sha256", "first_mismatch", "expected_byte", "actual_byte"} or target["predicate"] != PREDICATE:
        raise CourierError("unsupported witness failure predicate")
    if target["failure_class"] not in {"byte_substitution", "length_shortfall", "length_excess"}:
        raise CourierError("unsupported witness failure class")
    records, catalog, counts = {}, [], {}
    fields = {"tx", "at", "wire_hex", "kind", "epoch", "seq", "nth", "copies", "rule"}
    for tx, decision in enumerate(decisions, 1):
        if not isinstance(decision, dict) or set(decision) != fields:
            raise CourierError(f"invalid baseline decision shape at {tx}")
        if type(decision["tx"]) is not int or decision["tx"] != tx:
            raise CourierError("baseline tx IDs must be consecutive integers")
        raw = bytes.fromhex(decision["wire_hex"])
        if raw.hex() != decision["wire_hex"]:
            raise CourierError("baseline wire must use canonical lowercase hex")
        decode(raw, config)
        validate_copies(decision["copies"])
        for copy in decision["copies"]:
            if "flip_byte" in copy and not -len(raw) <= copy["flip_byte"] < len(raw):
                raise CourierError("baseline corruption index lies outside its guarded wire")
        counts[raw] = counts.get(raw, 0) + 1
        key = (raw, counts[raw])
        intervention = not same(decision["copies"], clean)
        item = {"id": f"d{tx:06d}" if intervention else None,
                "wire_nth": counts[raw], "decision": deepcopy(decision)}
        records[key] = item
        if intervention:
            catalog.append({"id": item["id"], "origin_tx": tx, "wire_hex": raw.hex(),
                            "wire_nth": counts[raw], "kind": decision["kind"],
                            "epoch": decision["epoch"], "seq": decision["seq"],
                            "copies": deepcopy(decision["copies"])})
    if len(catalog) > MAX_INTERVENTIONS:
        raise CourierError(f"witness exceeds {MAX_INTERVENTIONS} whole interventions")
    model = Witness(deepcopy(spec), payload, config, records, catalog)
    model.selection()
    return model


class GuardedSelector:
    def __init__(self, witness, selected):
        self.witness = witness
        self.selected = set(witness.selection(selected))
        self.counts = {}
        self.matches = []

    def __call__(self, raw, facts):
        occurrence = self.counts.get(raw, 0) + 1
        self.counts[raw] = occurrence
        original = self.witness.records.get((raw, occurrence))
        if original is None:
            return self.witness.spec["clean_copies"], None
        item_id = original["id"]
        if item_id is None or item_id in self.selected:
            if item_id is not None:
                self.matches.append({"id": item_id, "tx": facts["tx"], "wire_nth": occurrence})
            decision = original["decision"]
            return decision["copies"], decision["rule"]
        return self.witness.spec["clean_copies"], None


def execute(witness, selected=None):
    selected = witness.selection(selected)
    selector = GuardedSelector(witness, selected)
    result = simulate(witness.payload, witness.config, selector=selector)
    matched = {row["id"] for row in selector.matches}
    record = {"selected": selected, "observation": observe(witness.payload, result, witness.spec["target"]),
              "fingerprint": fingerprint(witness.payload, result), "matches": selector.matches,
              "unmatched": [item for item in selected if item not in matched]}
    return result, record


def replay_original(witness):
    baseline = witness.spec["baseline"]
    manifest = baseline["manifest"]
    result = simulate(witness.payload, witness.config, replay=baseline["decisions"])
    actual = fingerprint(witness.payload, result)
    if not same(actual["files"], manifest["files"]) or not same(result.stats, manifest.get("stats")):
        raise ReplayError("original witness bundle does not exactly replay")
    observation = observe(witness.payload, result, witness.spec["target"])
    if observation["outcome"] != "target_failure":
        raise ReplayError("original witness no longer has its bound completed-output failure")
    return result, {"observation": observation, "fingerprint": actual}


def export_witness(directory):
    manifest, payload, decisions = load_bundle(directory)
    config = Config.from_dict(manifest.get("config"))
    result = simulate(payload, config, replay=decisions)
    target = signature(payload, result.recovered)
    if target is None or observe(payload, result, target)["outcome"] != "target_failure":
        raise CourierError("export requires a completed, drained, structurally valid byte failure; incomplete is unknown")
    spec = {"schema": SCHEMA, "software_version": __version__,
            "input_b64": base64.b64encode(payload).decode("ascii"), "input_sha256": digest(payload),
            "config_sha256": object_digest(config.to_dict()),
            "baseline": {"manifest": manifest, "decisions": decisions},
            "clean_copies": [{"delay": config.delay_min}], "target": target,
            "binding_sha256": "", "selected": []}
    spec["binding_sha256"] = binding(spec)
    model = parse_witness(spec)
    spec["selected"] = model.ids
    model = parse_witness(spec)
    # Check the saved bytes, not just the trace, against executed baseline output.
    actual = fingerprint(payload, result)
    if not same(actual["files"], manifest["files"]) or not same(result.stats, manifest.get("stats")):
        raise ReplayError("export source bundle differs from strict replay")
    guarded, record = execute(model)
    if not same(fingerprint(payload, guarded), actual) or record["observation"]["outcome"] != "target_failure":
        raise ReplayError("all-enabled wire guards do not exactly reproduce the original run")
    return spec, model.catalog


def edit_witness(spec, disable=(), enable=()):
    model = parse_witness(spec)
    if set(disable) & set(enable):
        raise CourierError("the same intervention cannot be enabled and disabled together")
    if not set(disable) | set(enable) <= set(model.ids):
        raise CourierError("edit names an unknown intervention ID")
    edited = deepcopy(spec)
    edited["selected"] = sorted((set(model.selection()) - set(disable)) | set(enable))
    parse_witness(edited)
    return edited
