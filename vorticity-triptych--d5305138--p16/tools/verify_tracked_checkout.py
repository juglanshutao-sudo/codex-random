"""Verify an isolated copy made only from this project's actual Git index blobs.

Read-only Git operations. The temporary copy has no working-tree NPZ cache and
no .git directory. Evidence belongs to the owner, not an independent reviewer.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence/v3"


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(command, cwd, name, environment):
    start = time.perf_counter()
    result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, text=True)
    (EVIDENCE / f"tracked-only-{name}.stdout.txt").write_text(result.stdout)
    (EVIDENCE / f"tracked-only-{name}.stderr.txt").write_text(result.stderr)
    record = {"argv": command, "cwd": str(cwd), "exit_code": result.returncode,
              "wall_seconds": time.perf_counter() - start,
              "stdout": f"evidence/v3/tracked-only-{name}.stdout.txt",
              "stderr": f"evidence/v3/tracked-only-{name}.stderr.txt"}
    if result.returncode:
        raise RuntimeError(f"{name} failed with exit {result.returncode}: {result.stderr[-2000:]}")
    return record


PAIR_PROBE = r'''
import hashlib,json
from pathlib import Path
import numpy as np
from tidal.comparison import Pair
from tidal.comparison_render import source_binding
from tidal.core import Fluid
root=Path('.')
report=json.loads((root/'outputs/v3/comparison-report.json').read_text())
assert source_binding()==report['source_binding']
rows=[]
for part in report['parts']:
    frame=part['end_frame'];path=root/f'outputs/v3/checkpoints/pair-{frame:04d}.npz'
    with path.open('rb') as f: file_hash=hashlib.file_digest(f,'sha256').hexdigest()
    assert file_hash==part['checkpoint_sha256']
    pair=Pair.load(path)
    assert pair.frame==frame
    assert pair.physical_hash()==part['final_physical_sha256']
    assert pair.state_hash()==part['complete_pair_sha256']
    old=Fluid.load(root/f'outputs/master/checkpoints/frame-{frame:04d}.npz')
    equality={k:bool(np.array_equal(getattr(old,k),getattr(pair.control,k))) for k in ('u','v','p')}
    assert all(equality.values())
    rows.append({'frame':frame,'sha256':file_hash,'physical_sha256':pair.physical_hash(),
                 'complete_envelope_sha256':pair.state_hash(),'original_v1_flow_arrays_equal':equality})
assert len(rows)==6
result={'source_binding_matches':True,'strictly_loaded_pairs':rows}
(root/'evidence/v3/tracked-copy-pair-load.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
'''


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    repository = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=ROOT, text=True).strip())
    prefix = ROOT.relative_to(repository).as_posix() + "/"
    argv = ["git", "ls-files", "--stage", "-z", "--", prefix]
    raw = subprocess.check_output(argv, cwd=repository)
    entries = []
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        header, name = entry.decode().split("\t", 1)
        mode, blob, stage = header.split()
        if stage != "0" or mode not in ("100644", "100755") or not name.startswith(prefix):
            raise ValueError("Only ordinary stage-zero project files are accepted")
        relative = name[len(prefix):]
        if ".." in Path(relative).parts or Path(relative).is_absolute():
            raise ValueError("Unsafe index path")
        entries.append({"path": relative, "blob": blob, "mode": mode})
    names = {row["path"] for row in entries}
    required = {"tools/checkpoint_parts.py", "tools/verify_checkpoint_parts.py", "requirements.txt",
                "outputs/v3/comparison-report.json", "outputs/v3/verification.json", "outputs/v3/mass-ledger.csv",
                "outputs/v3/transport-comparison.mp4", "outputs/v3/tidemarks-conservative.mp4"}
    for frame in range(288, 1729, 288):
        stem = f"outputs/v3/checkpoints/pair-{frame:04d}.npz"
        required.add(stem + ".parts.json")
        required.update(stem + f".part-{part:03d}.bin" for part in range(3))
        required.add(f"outputs/master/checkpoints/frame-{frame:04d}.npz")
    missing = sorted(required - names)
    if missing:
        raise ValueError("Final payload is not yet in the index: " + ", ".join(missing))
    if any(name.startswith("outputs/v3/checkpoints/pair-") and name.endswith(".npz") for name in names):
        raise ValueError("Raw reconstructable pair NPZ must not be tracked")
    report = {"kind": "owner verification of actual indexed bytes, not independent review or remote-commit attestation",
              "started_utc": datetime.now(timezone.utc).isoformat(), "index_command": argv,
              "index_entries_sha256": hashlib.sha256(json.dumps(entries, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
              "indexed_files": len(entries), "initial_raw_pair_count": 0, "commands": []}
    with tempfile.TemporaryDirectory(prefix="tidal-tracked-only-") as folder:
        target = Path(folder) / ROOT.name
        target.mkdir()
        # Read the exact staged blob, never the similarly named working-tree file.
        total = 0
        with subprocess.Popen(["git", "cat-file", "--batch"], cwd=repository,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as process:
            for row in entries:
                process.stdin.write((row["blob"] + "\n").encode()); process.stdin.flush()
                header = process.stdout.readline().decode().strip().split()
                if len(header) != 3 or header[0] != row["blob"] or header[1] != "blob":
                    raise ValueError("Unexpected Git blob response")
                length = int(header[2]); destination = target / row["path"]
                destination.parent.mkdir(parents=True, exist_ok=True)
                remaining = length
                with destination.open("wb") as stream:
                    while remaining:
                        block = process.stdout.read(min(1024 * 1024, remaining))
                        if not block:
                            raise ValueError("Truncated Git blob")
                        stream.write(block); remaining -= len(block)
                if process.stdout.read(1) != b"\n":
                    raise ValueError("Unexpected Git blob terminator")
                destination.chmod(0o755 if row["mode"] == "100755" else 0o644)
                total += length
            process.stdin.close(); process.wait()
            if process.returncode:
                raise RuntimeError("Git cat-file failed")
        assert not list((target / "outputs/v3/checkpoints").glob("pair-*.npz"))
        report["indexed_bytes"] = total
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["MPLCONFIGDIR"] = str(Path(folder) / "matplotlib")
        report["commands"].append(run([sys.executable, "tools/checkpoint_parts.py", "restore"], target, "restore", environment))
        restored = sorted((target / "outputs/v3/checkpoints").glob("pair-*.npz"))
        assert len(restored) == 6
        for path in restored:
            manifest = json.loads(path.with_name(path.name + ".parts.json").read_text())
            assert path.stat().st_size == manifest["bytes"] and digest(path) == manifest["sha256"]
        report["restored_raw_pair_count"] = len(restored)
        report["commands"].append(run([sys.executable, "-c", PAIR_PROBE], target, "pair-load", environment))
        pairs = json.loads((target / "evidence/v3/tracked-copy-pair-load.json").read_text())
        report["pair_validation"] = pairs
        report["commands"].append(run([sys.executable, "-m", "tidal", "verify-comparison", "--output", "outputs/v3"], target, "verify-comparison", environment))
        verified = json.loads((target / "outputs/v3/verification.json").read_text())
        report["media_validation"] = {name: {"sha256": item["sha256"],
            "frames": int(item["ffprobe"]["streams"][0]["nb_read_frames"]),
            "seconds": float(item["ffprobe"]["format"]["duration"]),
            "full_decode_exit_code": item["full_decode_returncode"],
            "full_decode_stderr": item["full_decode_stderr"]} for name, item in verified["movies"].items()}
        report["mass_summary"] = verified["mass_summary"]
        report["rows"] = verified["rows"]
    report["completed_utc"] = datetime.now(timezone.utc).isoformat()
    report["status"] = "passed"
    report["working_tree_raw_cache_read"] = False
    report["simulation_source_modified"] = False
    report["temporary_copy_removed"] = True
    report["playback_performed"] = False
    (EVIDENCE / "tracked-only-verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "indexed_files": report["indexed_files"],
                      "restored_pairs": len(restored), "decoded_movies": 2}, indent=2))


if __name__ == "__main__":
    main()
