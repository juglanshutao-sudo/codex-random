"""Replay a real batch into process-crash and sector-persistence experiments."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

import engine
from engine import Vault, create
from format_pages import PAGE

BASE = [["put", f"k{i:03d}", str(i)] for i in range(72)]
TX = [["del", f"k{i:03d}"] for i in (0, 3, 25, 60)] + [
    ["put", "k040", "changed"], ["put", "k006a", "between"],
    *[["put", f"k{i:03d}", str(i)] for i in range(72, 93)],
]


def model(before, changes):
    result = before.copy()
    for op in changes:
        if op[0] == "del":
            result.pop(op[1], None)
        else:
            result[op[1]] = op[2]
    return result


OLD = model({}, BASE)
NEW = model(OLD, TX)


def recover(path):
    with Vault(path) as db:
        rows = list(db.scan())
        for label, generation, state in [("before", 1, OLD), ("after", 2, NEW)]:
            if db.generation == generation and rows == sorted(state.items()):
                return label
        raise AssertionError((db.generation, rows))


def ordinary_crash(path, target):
    event_count = 0

    def hook(event):
        nonlocal event_count
        event_count += 1
        if event_count == target:
            os._exit(81)

    with Vault(path, True) as db:
        db.batch(TX, hook)
    raise AssertionError("unreached failpoint")


def trace_batch(source, dest):
    shutil.copyfile(source, dest)
    events = []
    writes = []
    real_write, real_sync = engine.write_at, os.fsync

    def write(fd, image, offset):
        real_write(fd, image, offset)
        writes.append(("write", offset, bytes(image)))

    def sync(fd):
        real_sync(fd)
        writes.append(("barrier", 0, b""))

    with Vault(dest, True) as db:
        with patch.object(engine, "write_at", write), patch.object(os, "fsync", sync):
            db.batch(TX, events.append)
    return events, writes


def sector_images(original, trace, target, seed):
    """At each syscall cut, persist subsets of sectors since the last barrier."""
    stable = bytearray(original)
    pending = []
    rng = random.Random(seed)
    totals = Counter()
    cuts = []

    def apply(buffer, offset, part):
        end = offset + len(part)
        if end > len(buffer):
            buffer.extend(bytes(end - len(buffer)))
        buffer[offset:end] = part

    def verify(buffer, allowed):
        target.write_bytes(buffer)
        view = recover(target)
        assert view in allowed, (view, allowed)
        totals[view] += 1
        return view

    barriers = 0
    for event, offset, payload in trace:
        if event == "barrier":
            for p, chunk in pending:
                apply(stable, p, chunk)
            pending.clear()
            barriers += 1
            view = verify(stable, {"before"} if barriers == 1 else {"after"})
            cuts.append({"cut": "fsync", "observations": {view: 1}})
            continue
        pending.extend((offset + i, payload[i:i + 512]) for i in range(0, len(payload), 512))
        n = len(pending)
        root_stage = offset < 2 * PAGE
        if root_stage:
            masks = range(1 << n)
        else:
            masks = [0, (1 << n) - 1] + [rng.getrandbits(n) for _ in range(3)]
        observed = Counter()
        for mask in masks:
            image = stable.copy()
            for bit, (p, chunk) in enumerate(pending):
                if mask & (1 << bit):
                    apply(image, p, chunk)
            outcome = verify(image, {"before", "after"} if root_stage else {"before"})
            observed[outcome] += 1
        cuts.append({"cut": "slot write" if root_stage else "page write",
                     "pending_sectors": n, "observations": dict(observed)})
    return {"sector_bytes": 512, "seed": seed, "cuts": cuts, "totals": dict(totals)}


def run():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        source, attempt, traced = (folder / s for s in ["before", "attempt", "traced"])
        create(source)
        with Vault(source, True) as db:
            db.batch(BASE)
        assert recover(source) == "before"
        events, trace = trace_batch(source, traced)
        assert recover(traced) == "after"
        process = []
        for seq, event in enumerate(events, 1):
            shutil.copyfile(source, attempt)
            proc = subprocess.run([sys.executable, "-B", __file__, "child", str(attempt), str(seq)])
            assert proc.returncode == 81, proc.returncode
            observed = recover(attempt)
            expected = "after" if event in ("root-written", "root-synced") else "before"
            assert observed == expected, (seq, event, observed)
            process.append(dict(seq=seq, cut=event, reopened=observed))
        sector = sector_images(source.read_bytes(), trace, attempt, 7091)
        return {"python": platform.python_version(), "platform": platform.system(),
                "page_bytes": PAGE, "before_keys": len(OLD), "after_keys": len(NEW),
                "base_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "commit_sha256": hashlib.sha256(traced.read_bytes()).hexdigest(),
                "process_crashes": process, "sector_simulation": sector}


if __name__ == "__main__":
    if sys.argv[1:2] == ["child"]:
        ordinary_crash(sys.argv[2], int(sys.argv[3]))
    else:
        print(json.dumps(run(), indent=2))
