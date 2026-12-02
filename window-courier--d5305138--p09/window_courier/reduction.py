"""Bounded complement-deletion search with an explicit final-neighbor audit."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import tempfile

from . import __version__
from .bundle import json_bytes, write_bundle
from .config import CourierError
from .oracle import digest
from .witness import NEIGHBORHOOD, execute, parse_witness, replay_original

SCHEMA = "window-courier-reduction-v1"


def validate_budget(value):
    if type(value) is not int or not 0 <= value <= 10000:
        raise CourierError("max-runs must be an integer in [0, 10000], including baseline replay")


@contextmanager
def new_directory(destination):
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise CourierError(f"output already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=f".{destination.name}-", dir=destination.parent))
    try:
        yield temporary
        if destination.exists() or destination.is_symlink():
            raise CourierError(f"output appeared during write: {destination}")
        os.rename(temporary, destination)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def reduce_witness(spec, destination, max_runs=100):
    validate_budget(max_runs)
    witness = parse_witness(spec)
    initial = witness.selection()
    ledger, cache = [], {}
    best, best_result, best_entry = None, None, None

    with new_directory(destination) as output:
        witness_bytes = json_bytes(spec)
        (output / "witness.json").write_bytes(witness_bytes)

        def evaluate(selected):
            key = tuple(selected)
            if key in cache:
                return cache[key]
            if len(ledger) >= max_runs:
                return None
            result, record = execute(witness, selected)
            entry = dict(run=len(ledger) + 1, kind="candidate", **record)
            ledger.append(entry)
            cache[key] = (result, entry)
            return result, entry

        if max_runs:
            result, record = replay_original(witness)
            ledger.append(dict(run=1, kind="baseline", **record))
            write_bundle(output / "original", witness.payload, result)
            # Preserve the original manifest's producer/provenance as well as
            # its exact four core artifacts. Verification is freshly computed.
            (output / "original/manifest.json").write_bytes(json_bytes(spec["baseline"]["manifest"]))

        start = evaluate(initial) if ledger else None
        if start is not None:
            start_result, start_entry = start
            write_bundle(output / "initial", witness.payload, start_result)
            if start_entry["observation"]["outcome"] == "target_failure":
                best, best_result, best_entry = initial, start_result, start_entry

        if best:
            empty = evaluate([])
            if empty is not None and empty[1]["observation"]["outcome"] == "target_failure":
                best, best_result, best_entry = [], empty[0], empty[1]

        granularity = 2
        while best and len(best) >= 2 and len(ledger) < max_runs:
            granularity = min(granularity, len(best))
            chunks = [best[len(best) * i // granularity:len(best) * (i + 1) // granularity]
                      for i in range(granularity)]
            accepted = False
            for chunk in chunks:
                omitted = set(chunk)
                candidate = [item for item in best if item not in omitted]
                tested = evaluate(candidate)
                if tested is None:
                    break
                if tested[1]["observation"]["outcome"] == "target_failure":
                    best, best_result, best_entry = candidate, tested[0], tested[1]
                    granularity = max(2, granularity - 1)
                    accepted = True
                    break
            if accepted:
                continue
            if granularity == len(best):
                break
            granularity = min(len(best), granularity * 2)

        # A final audit uses the final set, never stale neighbors of a larger
        # set. A newly accepted single deletion restarts this audit.
        neighbors = []
        if best is not None:
            while True:
                neighbors, accepted = [], False
                for removed in best:
                    candidate = [item for item in best if item != removed]
                    tested = evaluate(candidate)
                    if tested is None:
                        neighbors.append({"removed": removed, "selected": candidate, "run": None,
                                          "outcome": "unknown", "reason": "reducer_run_budget"})
                        continue
                    entry = tested[1]
                    observation = entry["observation"]
                    if observation["outcome"] == "target_failure":
                        best, best_result, best_entry = candidate, tested[0], entry
                        accepted = True
                        break
                    neighbors.append({"removed": removed, "selected": candidate, "run": entry["run"],
                                      "outcome": observation["outcome"], "reason": observation["reason"]})
                if not accepted:
                    break
            write_bundle(output / "best", witness.payload, best_result)

        if best is not None and all(n["outcome"] in {"pass", "different_failure"} for n in neighbors):
            status, reason = "one_minimal", None
        elif start is not None and start[1]["observation"]["outcome"] in {"pass", "different_failure"}:
            status, reason = "not_target", "initial_selection_does_not_reproduce_bound_failure"
        else:
            status = "unknown"
            reason = ("unresolved_neighbor" if any(n["run"] is not None and n["outcome"] == "unknown" for n in neighbors)
                      else start[1]["observation"]["reason"] if start is not None and best is None
                      else "reducer_run_budget")
        certificate = {"schema": SCHEMA, "software_version": __version__,
                       "witness_sha256": digest(witness_bytes), "binding_sha256": spec["binding_sha256"],
                       "input_sha256": spec["input_sha256"], "config_sha256": spec["config_sha256"],
                       "target": spec["target"], "neighborhood": NEIGHBORHOOD,
                       "max_runs": max_runs, "runs_used": len(ledger), "evaluations": ledger,
                       "initial_selected": initial, "best_selected": best,
                       "best_run": best_entry["run"] if best_entry else None,
                       "neighbors": neighbors, "status": status, "reason": reason,
                       "global_minimum_claimed": False}
        (output / "certificate.json").write_bytes(json_bytes(certificate))
    return certificate
