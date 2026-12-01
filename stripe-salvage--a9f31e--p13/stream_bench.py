"""Measure separate Linux child peak RSS and byte-equivalence on a mixed erasure."""
import argparse
import filecmp
import json
import hashlib
import os
from pathlib import Path
import resource
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def measured(cli, cap, *args):
    start = time.monotonic()
    pid = os.fork()
    if pid == 0:
        if cap:
            limit = cap * 1024 ** 2
            resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), 1)
        os.execv(sys.executable, [sys.executable, "-B", str(cli), *map(str, args)])
    _, status, usage = os.wait4(pid, 0)
    if os.waitstatus_to_exitcode(status):
        raise RuntimeError(f"{args[0]} failed")
    return dict(command=args[0], peak_rss_KiB=usage.ru_maxrss,
                seconds=round(time.monotonic()-start, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, default=ROOT / "salvage.py")
    parser.add_argument("--mib", type=int, default=32)
    parser.add_argument("--cap-mib", type=int, default=0)
    opt = parser.parse_args()
    if opt.mib < 1 or opt.cap_mib < 0:
        parser.error("require a positive size and a nonnegative cap")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source, archive, output, rebuilt = [root / n for n in ("input","set","out","rebuilt")]
        block = bytes(range(256)) * 4096
        with source.open("wb") as out:
            for _ in range(opt.mib):
                out.write(block)
            out.write(b"end\x00\x00")
        results = [measured(opt.cli, opt.cap_mib, "encode", source, archive, "-k", 4, "-m", 2)]
        (archive / "shard-000.bin").unlink()
        with (archive / "shard-005.bin").open("r+b") as handle:
            handle.seek(-1, 2)
            b = handle.read(1)[0]
            handle.seek(-1, 2)
            handle.write(bytes([b ^ 128]))
        for action, targets in [("inspect",[]),("recover",[output]),("repair",[rebuilt])]:
            results.append(measured(opt.cli, opt.cap_mib, action, archive, *targets))
        assert filecmp.cmp(source, output, shallow=False)
        assert filecmp.cmp(archive / "manifest.json", rebuilt / "manifest.json", shallow=False)
        m = json.loads((rebuilt / "manifest.json").read_text())
        for i, expected in enumerate(m["shard_sha256"]):
            h = hashlib.sha256()
            with (rebuilt / f"shard-{i:03}.bin").open("rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            assert h.hexdigest() == expected
        print(json.dumps(dict(bytes=source.stat().st_size, cap_MiB=opt.cap_mib, run=results,
                              exact_payload=True, full_repair_hashes=True)))


if __name__ == "__main__":
    main()
