"""Cooperating leaf. Observe process activity separately from scheduler events."""
import fcntl
import json
import os
from pathlib import Path
import sys
import time


def change(action):
    with open("leaf.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = Path("leaves.jsonl")
        rows = [json.loads(row) for row in path.read_text().splitlines()] if path.exists() else []
        live = (rows[-1]["live"] if rows else 0) + (1 if action == "start" else -1)
        with path.open("a") as stream:
            print(json.dumps(dict(action=action, pid=os.getpid(), group=sys.argv[1],
                                  live=live, time_ns=time.monotonic_ns())), file=stream)
        if live == 3:
            Path("barrier.open").touch()


if sys.argv[1] == "control":
    Path(f"leaf.{os.getpid()}.ready").touch()
    with open("control.pipe", "rb", buffering=0) as gate:
        gate.read(1)
else:
    change("start")
    deadline = time.monotonic() + 6
    while not Path("barrier.open").exists():
        if time.monotonic() > deadline:
            raise RuntimeError("three-leaf barrier timed out")
        time.sleep(0.005)
    time.sleep(0.035)
    change("end")
