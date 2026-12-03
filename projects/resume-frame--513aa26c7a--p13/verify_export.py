"""Exercise the real CLI on inode aliases and a POSIX file-size write failure."""
import argparse
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tempfile


CLI = Path(__file__).resolve().with_name("resume_frame.py")


def tiny_file_quota():
    # Simulate a filled destination after 64 bytes without filling a shared disk.
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (64, 64))


def run(*args, quota=False):
    return subprocess.run(
        [sys.executable, "-B", CLI, *args], text=True, capture_output=True,
        preexec_fn=tiny_file_quota if quota else None,
    )


def probe():
    original = b'{"int":9}\n'
    rows = {}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for label in ("same-name", "hard-link", "symbolic-link", "distinct"):
            src, dst = root / (label + ".src"), root / (label + ".dst")
            src.write_bytes(original)
            if label == "same-name":
                dst = src
            elif label == "hard-link":
                os.link(src, dst)
            elif label == "symbolic-link":
                dst.symlink_to(src)
            result = run("run", src, "--export", dst)
            rows[label] = {"code": result.returncode, "source_intact": src.read_bytes() == original}
            if label == "distinct":
                rows[label]["replay_code"] = run("replay", dst).returncode
        src, archive = root / "quota.src", root / "existing.run"
        src.write_bytes(original)
        assert run("run", src, "--export", archive).returncode == 0
        previous = archive.read_bytes()
        src.write_text('{"add":[{"int":20},{"int":22}]}')
        before = set(root.iterdir())
        failed = run("run", src, "--export", archive, quota=True)
        rows["short-write"] = {
            "code": failed.returncode,
            "archive_intact": archive.read_bytes() == previous,
            "replay_code": run("replay", archive).returncode,
            "temporary_files_left": len(set(root.iterdir()) - before),
        }
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observe", action="store_true", help="report V1 failures without asserting")
    options = parser.parse_args()
    rows = probe()
    print(json.dumps(rows, indent=2))
    if not options.observe:
        for name in ("same-name", "hard-link", "symbolic-link"):
            assert rows[name] == {"code":2, "source_intact":True}, (name, rows[name])
        assert rows["distinct"] == {"code":0, "source_intact":True, "replay_code":0}
        assert rows["short-write"] == {
            "code":2, "archive_intact":True, "replay_code":0, "temporary_files_left":0}
