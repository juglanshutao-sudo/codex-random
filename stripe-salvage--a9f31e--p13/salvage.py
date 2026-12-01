#!/usr/bin/env python3
"""Encode, inspect, recover and repair one systematic Reed–Solomon stripe set."""
import argparse
from contextlib import ExitStack
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

from field import combine, interpolate

FORMAT = "stripe-salvage/1"
CODE = "rs-lagrange-gf256-0x11d-x=index"
KEYS = {"format", "code", "k", "m", "length", "shard_length", "sha256", "shard_sha256", "manifest_sha256"}


def checksum(data):
    return hashlib.sha256(data).hexdigest()


def canonical(meta):
    return json.dumps(meta, sort_keys=True, separators=(",", ":")).encode("ascii")


def part(i):
    return f"shard-{i:03}.bin"


def dimensions(k, m):
    if any(type(v) is not int or v < 1 for v in (k, m)) or k + m > 256:
        raise ValueError("require k >= 1, m >= 1 and k+m <= 256")


def manifest(archive):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate manifest key")
        return obj

    with regular(archive / "manifest.json") as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError("oversized manifest")
    meta = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if type(meta) is not dict or set(meta) != KEYS:
        raise ValueError("invalid manifest fields")
    if meta["format"] != FORMAT or meta["code"] != CODE:
        raise ValueError("unknown format or coding profile")
    k, m = meta["k"], meta["m"]
    dimensions(k, m)
    length, width = meta["length"], meta["shard_length"]
    if type(length) is not int or type(width) is not int or length < 0 or width != (length + k - 1) // k:
        raise ValueError("inconsistent length or shard_length")
    hashes = meta["shard_sha256"]
    if type(hashes) is not list or len(hashes) != k + m:
        raise ValueError("wrong number of shard digests")
    for h in [*hashes, meta["sha256"], meta["manifest_sha256"]]:
        if type(h) is not str or not re.fullmatch("[0-9a-f]{64}", h):
            raise ValueError("malformed SHA-256")
    signed = {key: value for key, value in meta.items() if key != "manifest_sha256"}
    if checksum(canonical(signed)) != meta["manifest_sha256"]:
        raise ValueError("manifest SHA-256 mismatch")
    return meta


def check_target(dest, archive=None):
    if os.path.lexists(dest):
        raise ValueError(f"destination already exists: {dest}")
    if archive is not None and dest.resolve().is_relative_to(archive.resolve()):
        raise ValueError("choose a destination outside the input shard set")


def publish_dir(staged, dest):
    # RENAME_NOREPLACE on a single filesystem closes the check/rename race.
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise ValueError("directory publication requires Linux renameat2")
    result = rename(-100, os.fsencode(staged), -100, os.fsencode(dest), 1)
    if result != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(dest))


BLOCK = 128 * 1024


def regular(path, reject_link=True):
    flags = os.O_RDONLY | os.O_NONBLOCK
    if reject_link:
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"expected regular file: {path}")
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def digest(handle):
    h = hashlib.sha256()
    for block in iter(lambda: handle.read(BLOCK), b""):
        h.update(block)
    return h.hexdigest()


def write_meta(staged, meta):
    (staged / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="ascii")


def code_lanes(nodes, inputs, targets, width):
    """Read at most 1 MiB of basis data for each byte-lane interval."""
    size = min(BLOCK, (1024 * 1024) // len(nodes))
    locations = {node: j for j, node in enumerate(nodes)}
    rows = [(i, None if i in locations else interpolate(nodes, i)) for i in targets]
    for offset in range(0, width, size):
        amount = min(size, width - offset)
        basis = [f.read(amount) for f in inputs]
        if any(len(b) != amount for b in basis):
            raise ValueError("basis changed or truncated during decoding")
        for i, row in rows:
            block = basis[locations[i]] if row is None else combine(row, basis)
            yield offset, i, block


def encode(source, dest, k, m):
    dimensions(k, m)
    check_target(dest)
    nodes = tuple(range(k))
    hashes = [hashlib.sha256() for _ in range(k+m)]
    payload_hash = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".stripe-") as tmp:
        staged = Path(tmp)
        with regular(source, False) as src:
            before = os.fstat(src.fileno())
            length = before.st_size
            width = (length + k - 1) // k
            for i in nodes:
                with (staged / part(i)).open("wb") as out:
                    for offset in range(0, width, BLOCK):
                        amount = min(BLOCK, width - offset)
                        actual = max(0, min(amount, length - i*width - offset))
                        block = src.read(actual)
                        if len(block) != actual:
                            raise ValueError("source truncated during encoding")
                        payload_hash.update(block)
                        block = block.ljust(amount, b"\0")
                        hashes[i].update(block)
                        out.write(block)
            after = os.fstat(src.fileno())
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError("source changed during encoding")
        with ExitStack() as files:
            basis = [files.enter_context((staged / part(i)).open("rb")) for i in nodes]
            parities = range(k, k+m)
            outs = {i: files.enter_context((staged / part(i)).open("wb")) for i in parities}
            for _, i, block in code_lanes(nodes, basis, parities, width):
                hashes[i].update(block)
                outs[i].write(block)
        meta = dict(format=FORMAT, code=CODE, k=k, m=m, length=length, shard_length=width,
                    sha256=payload_hash.hexdigest(), shard_sha256=[h.hexdigest() for h in hashes])
        meta["manifest_sha256"] = checksum(canonical(meta))
        write_meta(staged, meta)
        publish_dir(staged, dest)
    return dict(status="encoded", k=k, m=m, length=length, sha256=meta["sha256"],
                manifest_sha256=meta["manifest_sha256"])


def scan(archive, meta):
    good, missing, corrupt, unreadable = [], [], [], []
    for i, expected in enumerate(meta["shard_sha256"]):
        try:
            with regular(archive / part(i)) as f:
                valid = os.fstat(f.fileno()).st_size == meta["shard_length"] and digest(f) == expected
            (good if valid else corrupt).append(i)
        except FileNotFoundError:
            missing.append(i)
        except (ValueError, IsADirectoryError):
            corrupt.append(i)
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EPERM, errno.EIO):
                unreadable.append(i)
            elif error.errno == errno.ELOOP:
                corrupt.append(i)
            else:
                raise
    return good, missing, corrupt, unreadable


def materialize(archive, dest, meta, nodes, repair):
    k, width, length = meta["k"], meta["shard_length"], meta["length"]
    ids = range(k + meta["m"])
    hashes = [hashlib.sha256() for _ in ids]
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".stripe-") as tmp:
        staged = Path(tmp)
        payload = staged / "payload"
        with ExitStack() as files:
            inputs = [files.enter_context(regular(archive / part(i))) for i in nodes]
            outs = ([files.enter_context((staged / part(i)).open("wb")) for i in ids]
                    if repair else [])
            out = None if repair else files.enter_context(payload.open("wb"))
            for offset, i, block in code_lanes(nodes, inputs, ids, width):
                hashes[i].update(block)
                if repair:
                    outs[i].write(block)
                if i < k:
                    start = i*width + offset
                    actual = max(0, min(len(block), length - start))
                    if any(block[actual:]):
                        raise ValueError("nonzero payload padding")
                    if out is not None and actual:
                        out.seek(start)
                        out.write(block[:actual])
        for i, h in enumerate(hashes):
            if h.hexdigest() != meta["shard_sha256"][i]:
                raise ValueError(f"codeword inconsistent with manifest at shard {i}")
        payload_hash = hashlib.sha256()
        sources = [staged / part(i) for i in range(k)] if repair else [payload]
        remaining = length
        for path in sources:
            with path.open("rb") as f:
                while remaining:
                    block = f.read(min(remaining, BLOCK))
                    if not block:
                        break
                    remaining -= len(block)
                    payload_hash.update(block)
        if remaining or payload_hash.hexdigest() != meta["sha256"]:
            raise ValueError("payload SHA-256 inconsistent with manifest")
        if repair:
            write_meta(staged, meta)
            publish_dir(staged, dest)
        else:
            os.link(payload, dest)


def unpack(archive, action, dest=None):
    if dest is not None:
        check_target(dest, archive)
    meta = manifest(archive)
    k, m = meta["k"], meta["m"]
    good, missing, corrupt, unreadable = scan(archive, meta)
    available = len(good) >= k
    status = dict(k=k, m=m, missing=missing, corrupt=corrupt, unreadable=unreadable, valid=list(good),
                  recoverable_by_count=available, manifest_sha256=meta["manifest_sha256"])
    if action == "inspect":
        return dict(status="inspected", **status)
    if not available:
        raise ValueError(f"insufficient verified shards: {len(good)} available, {k} required; "
                         f"missing={missing}, corrupt={corrupt}, unreadable={unreadable}")
    nodes = tuple(good)[:k]
    materialize(archive, dest, meta, nodes, action == "repair")
    length = meta["length"]
    return dict(status="repaired" if action == "repair" else "recovered", basis=list(nodes),
                length=length, sha256=meta["sha256"], **status)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    enc = commands.add_parser("encode", help="create a new shard directory")
    enc.add_argument("source", type=Path)
    enc.add_argument("destination", type=Path)
    enc.add_argument("-k", type=int, required=True, help="number of data shards")
    enc.add_argument("-m", type=int, required=True, help="number of parity shards")
    for action, help_text in [("inspect", "check part digests and count usable shards"),
                              ("recover", "reconstruct the original file at a fresh path"),
                              ("repair", "rebuild all shards into a fresh directory")]:
        cmd = commands.add_parser(action, help=help_text)
        cmd.add_argument("archive", type=Path)
        if action != "inspect":
            cmd.add_argument("destination", type=Path)
    args = cli.parse_args()
    try:
        if args.action == "encode":
            result = encode(args.source, args.destination, args.k, args.m)
        else:
            result = unpack(args.archive, args.action, getattr(args, "destination", None))
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        cli.exit(2, f"stripe-salvage: {error}\n")
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
