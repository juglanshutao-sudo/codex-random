"""Check a relocation against literal expectations, real filesystem moves and optional PyBIDS."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parent
LOCAL = Path("sub-01/func/sub-01_task-rest_acq-longtr_bold.json")
ROOT = Path("task-rest_bold.json")
BROADER = Path("sub-01/sub-01_task-rest_bold.json")
TIE = Path("sub-01/func/sub-01_task-rest_bold.json")


def snapshot(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


def command(raw, target, proposal, out, move=None, code=0):
    args = [sys.executable, "-B", str(PROJECT / "impact.py"), str(raw), str(target),
            str(proposal), "--out", str(out)]
    if move is not None:
        args += ["--move-to", str(move)]
    run = subprocess.run(args, capture_output=True, text=True)
    assert run.returncode == code, (args, run.stdout, run.stderr)
    if code == 2:
        assert not out.exists()
        return
    report = json.loads((out / "impact.json").read_bytes())
    with (out / "impact.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        scan = next(s for s in report["scans"] if s["scan"] == row["scan"])
        assert json.loads(row["after_groups_json"]) == scan["after_groups"]
        assert json.loads(row["applicable_groups_json"]) == scan["groups"]
        assert row["conflict_transition"] == scan.get("conflict_transition", "")
        for version in ("before", "after"):
            if version + "_resolved_chains" in scan:
                assert json.loads(row[version + "_resolved_json"]) == scan[version + "_resolved_chains"]
    return report


def pybids_effective(raw):
    import bids
    from bids import BIDSLayout
    print("reference:", bids.__version__, "BIDSLayout(validate=False)", raw.name)
    layout = BIDSLayout(raw, validate=False)
    return {p.relative_to(raw).as_posix(): dict(layout.get_metadata(str(p)))
            for p in sorted(raw.rglob("*.nii.gz"))}


def verify(compare):
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        raw = tmp / "before"
        shutil.copytree(PROJECT / "examples/raw", raw)
        proposal = PROJECT / "examples/move-proposal.json"
        old_hashes = snapshot(raw)
        report = command(raw, LOCAL, proposal, tmp / "broaden", BROADER)
        assert old_hashes == snapshot(raw)
        assert report["edited_keys"] == []
        assert report["counts"] == {"value_changed": 1, "source_only": 1}
        assert report["target_diagnostic"]["exact_matches"] == 1
        assert report["after_target_diagnostic"]["exact_matches"] == 2
        # Materialize the exact plan only in a disposable copy and read bases afresh.
        physical = tmp / "after"
        shutil.copytree(raw, physical)
        (physical / LOCAL).unlink()
        shutil.copyfile(proposal, physical / BROADER)
        actual = command(physical, BROADER, proposal, tmp / "applied")
        before_ref = pybids_effective(raw) if compare else {}
        after_ref = pybids_effective(physical) if compare else {}
        for item, applied in zip(report["scans"], actual["scans"]):
            assert item["scan"] == applied["scan"] and item["after_groups"] == applied["groups"]
            assert {k["key"]: k["after"] for k in item["keys"]} == {
                k["key"]: k["before"] for k in applied["keys"]}
            old = {k["key"]: k["before"][-1]["value"] for k in item["keys"]}
            new = {k["key"]: k["after"][-1]["value"] for k in item["keys"]}
            if compare:
                assert before_ref[item["scan"]] == old and after_ref[item["scan"]] == new
            print("broaden", item["scan"], old, "->", new, item["outcome"])
        # Acquire a same-level competitor only on the longtr scan.
        tie = command(raw, ROOT, PROJECT / "examples/proposal.json", tmp / "tie", TIE, code=1)
        blocked = tie["scans"][1]
        assert blocked["conflict_transition"] == "introduced"
        assert set(blocked["after_groups"][-1]) == {TIE.as_posix(), LOCAL.as_posix()}
        assert blocked["before_resolved_chains"]["RepetitionTime"][-1]["value"] == 3
        assert blocked["keys"] == [] and "after_resolved_chains" not in blocked
        print("introduced", blocked["scan"], blocked["after_groups"][-1])
        # Recreate the proposed conflict physically and then simulate its repair.
        (raw / ROOT).rename(raw / TIE)
        repair = command(raw, TIE, PROJECT / "examples/proposal.json", tmp / "repair", ROOT, code=1)
        resolved = repair["scans"][1]
        assert resolved["conflict_transition"] == "resolved"
        assert resolved["after_resolved_chains"]["RepetitionTime"][-1] == {"source":LOCAL.as_posix(),"value":3}
        print("resolved", resolved["scan"], resolved["after_resolved_chains"])
        # A pre-existing collision and an unsafe path must never change inputs or publish output.
        before_bad = snapshot(raw)
        for i, dest in enumerate([LOCAL, Path("../outside_bold.json"),
                                  Path("derivatives/task-rest_bold.json"), Path("sub-98/bold.json")]):
            command(raw, TIE, proposal, tmp / f"bad-{i}", dest, code=2)
        assert before_bad == snapshot(raw)
        print("rejected 4 invalid destinations; raw byte digests unchanged")
        # Repair a run-index spelling without promoting a similarly named participant label.
        old_index = Path("sub-01_task-memory_run-1_bold.json")
        new_index = Path("sub-01_task-memory_run-01_bold.json")
        (raw / old_index).write_text('{"RepetitionTime":3.0}')
        for sub in ("01", "1"):
            folder = raw / f"sub-{sub}" / "func"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"sub-{sub}_task-memory_run-01_bold.nii").touch()
        spelling = command(raw, old_index, proposal, tmp / "spelling", new_index, code=1)
        memory = [s for s in spelling["scans"] if "task-memory" in s["scan"]]
        assert [(s["target_applies"], s["after_target_applies"], s["outcome"])
                for s in memory] == [(False, True, "value_changed"), (False, False, "out_of_scope")]
        assert [s["conflict_transition"] for s in spelling["scans"] if s["outcome"] == "ambiguous"] == ["persistent"]
        print("index rename", [(s["scan"], s["outcome"]) for s in memory], "; unrelated conflict persistent")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pybids", action="store_true", help="compare both physical trees using PyBIDS")
    verify(p.parse_args().pybids)
