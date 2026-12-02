"""Actual transport reconstruction and failure-boundary checks; no simulation edits."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from checkpoint_parts import PART_BYTES, digest, pack, restore, verify

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = []
    with tempfile.TemporaryDirectory(prefix="tidal-transport-verify-") as temp_name:
        temp = Path(temp_name)
        for manifest in sorted((ROOT / "outputs/v3/checkpoints").glob("*.npz.parts.json")):
            original = manifest.with_name(json.loads(manifest.read_text())["file"])
            restored = temp / "actual" / original.name
            result = restore(manifest, restored.parent)
            assert digest(original) == digest(restored)
            with np.load(original, allow_pickle=False) as a, np.load(restored, allow_pickle=False) as b:
                assert a.files == b.files
                keys = []
                for key in a.files:
                    assert a[key].dtype == b[key].dtype and a[key].shape == b[key].shape
                    assert a[key].tobytes() == b[key].tobytes()
                    keys.append(key)
            rows.append({"manifest": str(manifest.relative_to(ROOT)), "bytes": original.stat().st_size,
                         "sha256": result["sha256"], "full_file_identical": True,
                         "all_npz_arrays_byte_identical": keys,
                         "second_restore": restore(manifest, restored.parent)["status"]})

        fixture = temp / "fixture"
        fixture.mkdir()
        source = fixture / "pair-0001.npz"
        # A deterministic, valid ZIP with two parts makes ordering checks meaningful.
        np.savez(source, values=np.arange(PART_BYTES // 8 + 100, dtype=np.float64))
        packed = pack(source)
        manifest = Path(packed["manifest"])
        assert packed["parts"] == 2
        cases = []
        for kind in ("missing_part", "corrupt_part", "reordered_parts", "path_traversal", "false_full_hash", "boolean_size", "foreign_destination", "symlink_destination"):
            case = temp / kind
            shutil.copytree(fixture, case)
            candidate = case / manifest.name
            doc = json.loads(candidate.read_text())
            first = case / doc["parts"][0]["file"]
            output = case / "out"
            output.mkdir()
            target = output / doc["file"]
            foreign = case / "precious.txt"
            foreign.write_bytes(b"unrelated bytes must remain intact\n")
            if kind == "missing_part":
                first.unlink()
            elif kind == "corrupt_part":
                with first.open("r+b") as f:
                    f.seek(123); old = f.read(1); f.seek(123); f.write(bytes([old[0] ^ 1]))
            elif kind == "reordered_parts":
                doc["parts"].reverse()
            elif kind == "path_traversal":
                doc["parts"][0]["file"] = "../precious.txt"
            elif kind == "false_full_hash":
                doc["sha256"] = "0" * 64
            elif kind == "boolean_size":
                doc["parts"][0]["bytes"] = True
            elif kind == "foreign_destination":
                target.write_bytes(foreign.read_bytes())
            else:
                target.symlink_to(foreign)
            candidate.write_text(json.dumps(doc))
            before = digest(foreign)
            command = [sys.executable, str(ROOT / "tools/checkpoint_parts.py"), "restore", str(candidate), "--output-directory", str(output)]
            run = subprocess.run(command, capture_output=True, text=True)
            assert run.returncode == 2, (kind, run.stdout, run.stderr)
            assert digest(foreign) == before
            if kind == "foreign_destination":
                assert target.read_bytes() == foreign.read_bytes()
            elif kind == "symlink_destination":
                assert target.is_symlink()
            else:
                assert not target.exists()
            assert not list(output.glob(".checkpoint-restore-*"))
            cases.append({"case": kind, "exit_code": run.returncode, "stderr": run.stderr.strip(),
                          "foreign_bytes_unchanged": True, "partial_output_not_published": True})
        assert verify(manifest)["verified"]
    report = {"kind": "root-authored lossless repository transport verification, not independent project review",
              "original_limit_failure": {"http_status": 400, "request_limit_bytes": 16 * 1024 * 1024,
                  "attempted_original_bytes": 17020636, "tool_message": "MCP request body is invalid or exceeds the 16 MiB limit"},
              "part_bytes": PART_BYTES, "real_checkpoint_restorations": rows,
              "deterministic_two_part_fixture_failure_cases": cases,
              "simulation_source_or_original_checkpoint_bytes_modified": False}
    destination = ROOT / "evidence/v3/checkpoint-transport-verification.json"
    destination.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"actual_checkpoints": len(rows), "failure_cases_rejected": len(cases), "report": str(destination)}, indent=2))


if __name__ == "__main__":
    main()
