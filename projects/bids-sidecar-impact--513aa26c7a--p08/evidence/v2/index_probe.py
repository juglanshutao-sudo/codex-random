"""Use the same raw tree in the CLI and (optionally) PyBIDS, without reading image bytes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

PROJECT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--pybids", action="store_true")
parser.add_argument("--expect-diagnostics", action="store_true")
args = parser.parse_args()
with tempfile.TemporaryDirectory() as scratch:
    parent = Path(scratch)
    raw = parent / "raw"
    raw.mkdir()
    (raw / "dataset_description.json").write_text('{"Name":"index probe","BIDSVersion":"1.11.2"}')
    target = "sub-01_task-memory_run-1_bold.json"
    (raw / target).write_text('{"RepetitionTime":1}')
    (parent / "proposal.json").write_text('{"RepetitionTime":2}')
    scans = []
    for subject, task in (("01", "memory"), ("01", "rest"), ("1", "memory")):
        folder = raw / f"sub-{subject}" / "func"
        folder.mkdir(parents=True, exist_ok=True)
        scan = folder / f"sub-{subject}_task-{task}_run-01_bold.nii.gz"
        scan.touch()
        scans.append(scan)
    cmd = [sys.executable, "-B", str(PROJECT / "impact.py"), str(raw), target,
           str(parent / "proposal.json"), "--out", str(parent / "export")]
    result = subprocess.run(cmd, text=True, capture_output=True, check=True)
    report = json.loads((parent / "export/impact.json").read_text())
    print("local preflight counts:", report["counts"])
    print("local diagnostic:", json.dumps(report.get("target_diagnostic"), sort_keys=True))
    assert report["counts"] == {"out_of_scope": 3}
    if args.expect_diagnostics:
        diag = report["target_diagnostic"]
        assert diag["exact_matches"] == 0 and diag["ancestor_scans"] == 3
        assert [item["scan"] for item in diag["index_variants"]] == [scans[0].relative_to(raw).as_posix()]
        assert diag["index_variants"][0]["differences"] == [{"entity":"run","target":"1","scan":"01"}]
        assert "ZERO MATCH" in result.stdout
    if args.pybids:
        import bids
        from bids import BIDSLayout
        layout = BIDSLayout(raw, validate=False)
        print("PyBIDS", bids.__version__, "BIDSLayout(validate=False).get_metadata")
        for scan in scans:
            metadata = layout.get_metadata(str(scan))
            print(scan.relative_to(raw), json.dumps(metadata, sort_keys=True))
