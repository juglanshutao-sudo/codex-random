"""Actual V3 CLI comparison using the retained V1 thread-race recording.

The dependency is deliberately declared from workload knowledge, never inferred
from equal values or passed off as a unique read-from relationship.
"""
from pathlib import Path
import copy
import json
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from history_witness.history import read_history
from history_witness.io import write_json

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = (Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "artifacts/v3/demo").resolve()
    out.mkdir(parents=True, exist_ok=True)
    original = ROOT / "artifacts/demo/set-racy.jsonl"
    h = read_history(original)
    adds = [op.id for op in h.operations if op.name == "add"]
    snapshot = next(op.id for op in h.operations if op.name == "snapshot")
    declared = {"format": "history-witness-dependencies/v1", "history_sha256": h.digest,
                "requires": {snapshot: adds},
                "description": "User-declared workload retention: keep both completed adds with the snapshot; no unique read-from inference."}
    depfile = out / "declared.dependencies.json"
    write_json(depfile, declared)
    runs = []

    def run(name, args, expected=0):
        command = [sys.executable, "-B", "-m", "history_witness", *map(str, args)]
        r = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=45)
        (out / f"{name}.stdout.txt").write_text(r.stdout)
        (out / f"{name}.stderr.txt").write_text(r.stderr)
        item = {"name": name, "argv": [str(a).replace(str(ROOT) + "/", "") for a in command],
                "exit_code": r.returncode, "expected_exit_code": expected,
                "stdout": f"{name}.stdout.txt", "stderr": f"{name}.stderr.txt"}
        runs.append(item)
        if r.returncode != expected:
            raise RuntimeError((item, r.stdout, r.stderr))
        return json.loads(r.stdout or r.stderr)

    reports = {}
    for mode in ("formal", "closed"):
        reduced, report = out/f"{mode}.jsonl", out/f"{mode}.report.json"
        args = ["minimize", original, "--output", reduced, "--report", report]
        if mode == "closed":
            args += ["--dependencies", depfile, "--output-dependencies", out/"closed.dependencies.json"]
        reports[mode] = run(f"minimize-{mode}", args)
        args = ["verify-reduction", original, reduced, report, "--output", out/f"{mode}.verification.json"]
        if mode == "closed":
            args += ["--dependencies", depfile]
        run(f"verify-{mode}", args)
        run(f"check-{mode}", ["check", reduced, "--output", out/f"{mode}.analysis.json", "--svg", out/f"{mode}.svg"], 1)
    run("repeat-closed", ["minimize", out/"closed.jsonl", "--dependencies", out/"closed.dependencies.json",
        "--output", out/"repeated.jsonl", "--report", out/"repeated.report.json", "--output-dependencies", out/"repeated.dependencies.json"])
    run("verify-repeated", ["verify-reduction", out/"closed.jsonl", out/"repeated.jsonl", out/"repeated.report.json",
                             "--dependencies", out/"closed.dependencies.json"])
    run("unknown-start", ["minimize", original, "--dependencies", depfile, "--max-states", "0",
        "--output", out/"unknown.jsonl", "--report", out/"unknown.report.json", "--output-dependencies", out/"unknown.dependencies.json"], 2)
    run("incomplete-closed", ["minimize", original, "--dependencies", depfile, "--max-checks", "1",
        "--output", out/"incomplete.jsonl", "--report", out/"incomplete.report.json"], 2)
    run("verify-incomplete", ["verify-reduction", original, out/"incomplete.jsonl", out/"incomplete.report.json", "--dependencies", depfile])
    run("verify-budget", ["verify-reduction", original, out/"closed.jsonl", out/"closed.report.json", "--max-checks", "1"], 2)
    invalid = copy.deepcopy(declared)
    invalid["requires"][snapshot].append("not-an-operation")
    write_json(out/"invalid.dependencies.json", invalid)
    run("invalid-declaration", ["minimize", original, "--dependencies", out/"invalid.dependencies.json",
        "--output", out/"invalid.jsonl", "--report", out/"invalid.report.json"], 3)
    invalid = copy.deepcopy(declared)
    invalid["history_sha256"] = "0" * 64
    write_json(out/"stale.dependencies.json", invalid)
    run("stale-declaration", ["minimize", original, "--dependencies", out/"stale.dependencies.json",
        "--output", out/"stale.jsonl", "--report", out/"stale.report.json"], 3)
    bad_report = copy.deepcopy(reports["closed"])
    bad_report["final_trials"][0]["candidate_sha256"] = "0" * 64
    write_json(out/"tampered.report.json", bad_report)
    run("tampered-report", ["verify-reduction", original, out/"closed.jsonl", out/"tampered.report.json"], 3)
    assert reports["formal"]["retained_ids"] == [snapshot]
    assert reports["closed"]["retained_ids"] == [op.id for op in h.operations]
    assert read_history(out/"closed.jsonl").digest == read_history(out/"repeated.jsonl").digest == h.digest
    write_json(out/"commands.json", runs)
    summary = {"source": "retained V1 real set-racy recording", "original_sha256": h.digest,
               "formal": {k:reports["formal"][k] for k in ("mode", "minimality", "operations", "retained_ids")},
               "declared_dependencies": {k:reports["closed"][k] for k in ("mode", "minimality", "operations", "retained_ids")},
               "actual_cli_commands": len(runs), "all_expected_exit_codes": True,
               "repeat_same_history_digest": True, "causal_replay_claimed": False,
               "globally_smallest_claimed": False}
    write_json(out/"comparison.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
