"""Kill disposable writers at named filesystem boundaries and reopen via the CLI."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import kiln


APPEND = [["del", "fuel"], ["set", "clay", "dry"]]
OLD = {"fuel": "wood", "clay": "wet"}
NEW = {"clay": "dry"}
PHASES = (
    "append-before-write", "append-half-body", "append-before-file-sync",
    "append-after-file-sync", "compact-before-stage-sync", "compact-after-stage-sync",
    "compact-before-replace", "compact-after-replace", "compact-after-directory-sync",
)


def terminate():
    os.kill(os.getpid(), signal.SIGKILL)


class InterruptedAppend:
    def __init__(self, file, phase):
        self.file = file
        self.phase = phase

    def __getattr__(self, key):
        return getattr(self.file, key)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.file.close()

    def write(self, data):
        if self.phase == "append-half-body":
            length = kiln.HEADER.unpack(data[:kiln.HEADER.size])[2]
            cut = kiln.HEADER.size + kiln.WORD.size + length // 2
            self.file.write(data[:cut])
            self.file.flush()
        terminate()


def worker(path, phase):
    real_open = Path.open
    real_sync = os.fsync
    real_replace = os.replace
    sync_count = 0

    def monitored_open(self, mode="r", *args, **kwargs):
        file = real_open(self, mode, *args, **kwargs)
        if self == path and mode == "a+b" and phase in PHASES[:2]:
            return InterruptedAppend(file, phase)
        return file

    def monitored_sync(fd):
        nonlocal sync_count
        sync_count += 1
        if sync_count == 1 and phase in ("append-before-file-sync", "compact-before-stage-sync"):
            terminate()
        real_sync(fd)
        if sync_count == 1 and phase in ("append-after-file-sync", "compact-after-stage-sync"):
            terminate()
        if sync_count == 2 and phase == "compact-after-directory-sync":
            terminate()

    def monitored_replace(src, dst):
        if phase == "compact-before-replace":
            terminate()
        real_replace(src, dst)
        if phase == "compact-after-replace":
            terminate()

    with patch.object(Path, "open", monitored_open), patch.object(os, "fsync", monitored_sync), \
            patch.object(os, "replace", monitored_replace):
        if phase.startswith("append"):
            kiln.append(path, APPEND)
        else:
            kiln.compact(path)
    raise RuntimeError(f"missed requested boundary {phase}")


def cli(action, path, ops=None, code=0):
    cmd = [sys.executable, "-B", kiln.__file__, action, str(path)]
    if ops is not None:
        cmd.append("-")
    p = subprocess.run(cmd, input=json.dumps(ops), capture_output=True, text=True, timeout=10)
    if p.returncode != code:
        raise AssertionError((cmd, p.returncode, p.stdout, p.stderr))
    return json.loads(p.stdout)


def run():
    rows = []
    for phase in PHASES:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "ware"
            cli("append", path, [["set", "clay", "raw"], ["set", "fuel", "wood"]])
            cli("append", path, [["set", "clay", "wet"]])
            old_bytes = path.read_bytes()
            proc = subprocess.run([sys.executable, "-B", __file__, "--worker", phase, str(path)],
                                  capture_output=True, text=True, timeout=10)
            if proc.returncode != -signal.SIGKILL:
                raise AssertionError((phase, proc.returncode, proc.stderr))
            torn = phase == "append-half-body"
            appended = phase in ("append-before-file-sync", "append-after-file-sync")
            compacted = phase in ("compact-after-replace", "compact-after-directory-sync")
            expected = NEW if appended else OLD
            commits = 3 if appended else 1 if compacted else 2
            result = cli("inspect", path, code=3 if torn else 0)
            assert (result["state"], len(result["boundaries"])) == (expected, commits), phase
            if torn:
                repair = cli("repair", path)
                assert repair["removed_bytes"] > 0
            if not appended and not compacted:
                assert path.read_bytes() == old_bytes, phase
            cli("append", path, [["set", "reopened", "yes"]])
            assert cli("inspect", path)["state"] == {**expected, "reopened": "yes"}, phase
            rows.append({"boundary": phase, "commits": commits, "status": result["status"],
                         "verified_bytes": result["valid_end"], "reopened_append": True})
    return rows


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker" and sys.argv[2] in PHASES:
        worker(Path(sys.argv[3]), sys.argv[2])
    else:
        print(json.dumps(run(), indent=2))
