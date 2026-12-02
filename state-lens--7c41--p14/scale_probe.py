"""Reproduce the two serialized boundaries, a product-budget case and a deep refinement."""
import json
from pathlib import Path
import tempfile
from time import perf_counter

import state_lens as lens
from oracle import verify_certificate
from test_compact import cycle
from test_limits import review_model, boundary_model, encode
from test_state_lens import cli


def export_check(model):
    with tempfile.TemporaryDirectory() as directory:
        original, exported = [Path(directory) / name for name in ("original", "exported")]
        original.write_bytes(encode(model))
        result = cli("minimize", original, "--table")
        assert result.returncode == 0, result.stderr
        exported.write_bytes(result.stdout.encode())
        reopened = cli("compare", original, exported, "--compact")
        proof = json.loads(reopened.stdout)
        assert reopened.returncode == 0 and proof["equivalent"]
        machine = lens.read_model(exported)
        verify_certificate(model, machine, proof["certificate"])
        run = cli("run", exported, model["alphabet"][0])
        assert run.returncode == 0, run.stderr
        assert json.loads(run.stdout)[0]["out"] == model["states"][model["initial"]][model["alphabet"][0]]["out"]
        return dict(input_bytes=original.stat().st_size, export_bytes=exported.stat().st_size,
                    initial=machine["initial"], classes=len(machine["states"]), compare_exit=reopened.returncode,
                    replay_exit=run.returncode)


def full_scan_reference(model):
    rows = model["states"]
    groups = {state: 0 for state in rows}
    rounds = 0
    while True:
        signatures, refined = {}, {}
        for state, row in rows.items():
            signature = tuple((edge["out"], groups[edge["next"]]) for edge in row.values())
            refined[state] = signatures.setdefault(signature, len(signatures))
        rounds += 1
        if groups == refined:
            return rounds, len(set(groups.values()))
        groups = refined


def main():
    print("review", json.dumps(export_check(review_model()), sort_keys=True))
    print("exact UTF-8 byte boundary", json.dumps(export_check(boundary_model()), sort_keys=True))
    left, right = cycle(509), cycle(503)
    try:
        lens.compare(left, right)
    except lens.ModelError as exc:
        assert "250000" in str(exc)
    else:
        raise AssertionError("expected product budget")
    certificate = lens.compare(left, right, compact=True)["certificate"]
    verify_certificate(left, right, certificate)
    print("509 x 503 coprime cycles: 256027 reachable pairs, explicit relation stopped at 250000; "
          f"{sum(map(len, certificate.values()))} verified state labels, "
          f"{len(set(certificate['left'].values()))} shared class")
    m = cycle(1024, mark=True)
    t = perf_counter()
    rounds, count = full_scan_reference(m)
    baseline_time = perf_counter() - t
    t = perf_counter()
    minimized = lens.minimize(m)
    refined_time = perf_counter() - t
    assert len(minimized["classes"]) == count == 1024
    verify_certificate(m, minimized["machine"], lens.compare(m, minimized["machine"], compact=True)["certificate"])
    print(f"1024-state marked ring: full signature reference {rounds} passes, {baseline_time:.4f}s; "
          f"worklist quotient {count} classes, {refined_time:.4f}s (single local run)")


if __name__ == "__main__":
    main()
