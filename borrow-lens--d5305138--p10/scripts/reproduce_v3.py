"""Rebuild V3 evidence without overwriting V1 production or review evidence."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence" / "v3"
COMMANDS = []


def save(name, value):
    (EVIDENCE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def hashes(paths):
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def implementation_files():
    paths = [ROOT / "pyproject.toml"]
    for directory, pattern in (("borrow_lens", "*.py"), ("tests", "*.py"), ("scripts", "*.py"), ("examples", "*.own")):
        paths.extend((ROOT / directory).glob(pattern))
    return hashes(paths)


def protected_v1_status():
    baseline = json.loads((EVIDENCE / "protected-v1-files.json").read_text())["files"]
    production, review_changes = 0, []
    for filename, previous_hash in baseline.items():
        path = ROOT / filename
        current_hash = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        if filename.startswith("evidence/"):
            if previous_hash != current_hash:
                raise AssertionError(f"frozen V1 production evidence changed: {filename}")
            production += 1
        elif previous_hash != current_hash:
            review_changes.append({"path": filename, "before": previous_hash, "after": current_hash})
    return {"v1_production_files_unchanged": production, "v1_production_evidence_unchanged": True,
            "review_file_changes_observed": review_changes,
            "review_note": "Review paths are not written by this script or the project owner. Root reported reviewer-authorized remote-equivalence additions and temporary-copy cleanup; observations do not trigger restoration."}


def run(arguments, expected=0, save_as=None, python=True):
    command = [sys.executable, "-B", *arguments] if python else arguments
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=60)
    COMMANDS.append({"command": ["python3", "-B", *arguments] if python else arguments,
                     "exit_code": result.returncode, "expected_exit_code": expected})
    if save_as:
        (EVIDENCE / save_as).write_text(result.stdout + result.stderr)
    if result.returncode != expected:
        raise RuntimeError(f"unexpected exit {result.returncode}: {command}\n{result.stdout}\n{result.stderr}")
    return result


def main():
    COMMANDS.clear()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    protected_before = protected_v1_status()
    source_before = implementation_files()
    sys.path.insert(0, str(ROOT))
    test_count = unittest.defaultTestLoader.discover(str(ROOT / "tests")).countTestCases()
    run(["-m", "unittest", "discover", "-s", "tests", "-v"], save_as="unittest.txt")
    oracle = json.loads(run(["scripts/validate_explanations.py"], save_as="path-oracle.json").stdout)
    run(["scripts/check_install.py", "--evidence-dir", "evidence/v3"], save_as="install-check-output.txt")
    cases = [
        ("last-use-nll", "last_use", [], 0),
        ("last-use-lexical", "last_use", ["--lifetime", "lexical"], 1),
        ("borrow-conflict", "borrow_conflict", [], 1),
        ("may-only", "may_only", [], 1),
        ("loop-conflict", "loop_conflict", [], 1),
        ("safe-cycle", "safe_cycle", [], 0),
        ("budget-exhausted", "safe_cycle", ["--max-steps", "1"], 3),
        ("move-error", "move_error", [], 1),
        ("drop-order", "drop_order", [], 1),
        ("user-template", "user_template", [], 0),
        ("syntactic-future", "syntactic_future", [], 1),
        ("why-live-may", "why_live_may", [], 1),
        ("loop-budget", "loop_conflict", ["--max-steps", "1"], 3),
    ]
    summaries, comparisons, reports = [], [], {}
    for name, source, flags, expected in cases:
        command = ["-m", "borrow_lens", "analyze", f"examples/{source}.own", *flags]
        run([*command, "--details"], expected, f"{name}.txt")
        report = json.loads(run([*command, "--format", "json"], expected, f"{name}.json").stdout)
        reports[name] = report
        explanations = [d["why_live"] for d in report["static"]["diagnostics"] if "why_live" in d]
        summaries.append({"case": name, "status": report["status"], "exit_code": expected,
                          **report["summary"], "explanation_kinds": [e["kind"] for e in explanations],
                          "why_live_paths": [e["node_path"] for e in explanations]})
        old_path = ROOT / "evidence" / f"{name}.json"
        if old_path.is_file():
            old = json.loads(old_path.read_text())
            for key in ("status", "exit_code", "source", "lifetime_mode", "summary", "concrete", "internal_unmatched_errors"):
                if report[key] != old[key]:
                    raise AssertionError(f"V1 semantic regression: {name}/{key}")
            stripped = copy.deepcopy(report["static"])
            if stripped.pop("explanation_failures"):
                raise AssertionError("missing a future-use explanation")
            for diagnostic in stripped["diagnostics"]:
                diagnostic.pop("why_live", None)
            if stripped != old["static"]:
                raise AssertionError(f"V1 static semantic regression: {name}")
            comparisons.append({"case": name, "v1_semantics_and_concrete_traces_equal": True})
    for name, source in (("loop-conflict", "loop_conflict"), ("syntactic-future", "syntactic_future"), ("why-live-may", "why_live_may")):
        run(["-m", "borrow_lens", "analyze", f"examples/{source}.own", "--format", "json",
             "--output", f"evidence/v3/{name}-export.json", "--dot", f"evidence/v3/{name}.dot",
             "--dot-focus", "D001", "--witness-dir", f"evidence/v3/{name}-witnesses", "--force"], 1)
    run(["-m", "borrow_lens", "replay", "examples/loop_conflict.own", "evidence/v3/loop-conflict-witnesses/W001.json",
         "--format", "json"], save_as="replayed-v3-witness.json")
    run(["-m", "borrow_lens", "replay", "examples/loop_conflict.own", "evidence/witnesses/W001.json",
         "--format", "json"], save_as="replayed-v1-witness.json")
    why = reports["loop-conflict"]["static"]["diagnostics"][0]["why_live"]
    save("explanation-only.json", why)
    run(["-m", "borrow_lens", "replay", "examples/loop_conflict.own", "evidence/v3/explanation-only.json",
         "--format", "json"], 2, "explanation-rejected-as-witness.json")
    rendered = []
    if shutil.which("dot"):
        for name in ("loop-conflict", "syntactic-future", "why-live-may"):
            run(["dot", "-Tpng", f"evidence/v3/{name}.dot", "-o", f"evidence/v3/{name}.png"], python=False)
            rendered.append(f"evidence/v3/{name}.png")
    old = json.loads((ROOT / "evidence" / "loop-conflict.json").read_text())
    save("before-after.json", {"v1_report": "evidence/loop-conflict.json", "v3_report": "evidence/v3/loop-conflict.json",
         "v1_version": old["version"], "v3_version": reports["loop-conflict"]["version"],
         "v1_has_explicit_why_live_path": "why_live" in old["static"]["diagnostics"][0],
         "v3_shortest_path": why["node_path"], "v3_edges": why["edge_count"], "v3_next_use": why["target_use"],
         "concrete_witness_unchanged": old["concrete"]["witnesses"] == reports["loop-conflict"]["concrete"]["witnesses"],
         "static_path_is_not_execution_witness": not why["execution_witness"]})
    source_after = implementation_files()
    if source_before != source_after:
        raise AssertionError("implementation changed during the evidence run")
    protected_after = protected_v1_status()
    save("source-manifest.json", {"scope": "executable sources, tests, scripts and IR inputs",
         "files": source_before, "unchanged_during_run": True,
         "aggregate_sha256": hashlib.sha256(json.dumps(source_before, sort_keys=True).encode()).hexdigest()})
    save("v1-preservation.json", {"before": protected_before, "after": protected_after})
    save("semantic-compatibility.json", comparisons)
    save("summary.json", {"schema": "borrow-lens-v3-evidence/v1", "version": reports["loop-conflict"]["version"],
         "python": sys.version.split()[0], "tests": test_count, "oracle": oracle, "cases": summaries,
         "v1_semantic_comparisons": len(comparisons), "rendered_graphs": rendered,
         "v1_review": "independent pass; V2 no-change recheck", "v3_independent_review": "pending"})
    save("commands.json", COMMANDS)
    print(f"V3 evidence rebuilt: {test_count} tests, {len(cases)} cases, {oracle['queries']} independent path queries; V1 production evidence preserved.")


if __name__ == "__main__":
    main()
