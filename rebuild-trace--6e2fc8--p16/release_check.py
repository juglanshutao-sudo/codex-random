"""Build, reopen, execute and reproduce the actual Rebuild Trace source release."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent


def command(root, script, *args):
    output = subprocess.check_output([sys.executable, "-B", str(root / script), *args],
                                     cwd=root, text=True)
    return json.loads(output)


def build(root):
    started = time.perf_counter()
    report = command(root, "rebuild.py", "build", "-f", "release.json", "--json")
    return report["targets"], (time.perf_counter() - started) * 1000


def audit_release(place, output):
    work = place / "source"
    work.mkdir()
    manifest = json.loads((HERE / "release.json").read_bytes())
    members = manifest["rules"]["SHA256SUMS"]["action"]["names"]
    for name in members:
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / name, work / name)
    events, cold = build(work)
    warm = []
    for _ in range(5):
        repeat, elapsed = build(work)
        assert all(e["status"] == "reuse" for e in repeat)
        warm.append(round(elapsed, 3))
    archive = work / "dist" / "rebuild-trace-source.zip"
    restored = place / "recipient"
    restored.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == sorted([*members, "SHA256SUMS"])
        assert z.testzip() is None
        checks = dict(line.split("  ")[::-1] for line in z.read("SHA256SUMS").decode().splitlines())
        assert sorted(checks) == sorted(members)
        for name in members:
            data = z.read(name)
            assert data == (HERE / name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == checks[name]
            target = restored / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    reader = command(restored, "demo.py")
    build(restored)
    data = archive.read_bytes()
    assert data == (restored / "dist" / archive.name).read_bytes()
    if output:
        with output.open("xb") as file:
            file.write(data)
    return {"environment": [platform.system(), platform.machine(), platform.python_version()],
            "artifact": archive.name, "files_checked": len(members), "archive_bytes": len(data),
            "archive_sha256": hashlib.sha256(data).hexdigest(), "reopened_archive_runs_demo": True,
            "rebuilt_from_zip_byte_identical": True, "reader_demo_sha256": reader["zip_after_edit"],
            "cold_actions": len(events), "cold_wall_ms": round(cold, 3),
            "warm_wall_ms": warm, "warm_median_ms": statistics.median(warm),
            "timing_scope": "Full CLI invocation including interpreter startup, local temporary filesystem."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="save verified archive to a new file")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit_release(Path(tmp), args.output), indent=2))
