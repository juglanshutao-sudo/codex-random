#!/usr/bin/env python3
"""Encode, inspect, recover and repair one systematic Reed–Solomon stripe set."""
import argparse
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


def read_file(path, limit=None, reject_link=False):
    flags = os.O_RDONLY | os.O_NONBLOCK
    if reject_link:
        flags |= os.O_NOFOLLOW
    with os.fdopen(os.open(path, flags), "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError(f"expected regular file: {path}")
        return handle.read() if limit is None else handle.read(limit)


def manifest(archive):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate manifest key")
        return obj

    raw = read_file(archive / "manifest.json", 65537, True)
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


def write_set(dest, meta, blocks):
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".stripe-") as staging:
        staged = Path(staging)
        for i, data in enumerate(blocks):
            (staged / part(i)).write_bytes(data)
        (staged / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="ascii")
        publish_dir(staged, dest)


def publish_file(dest, data):
    with tempfile.NamedTemporaryFile(dir=dest.parent, prefix=".stripe-") as staged:
        staged.write(data)
        staged.flush()
        os.link(staged.name, dest)


def encode(source, dest, k, m):
    dimensions(k, m)
    check_target(dest)
    data = read_file(source)
    width = (len(data) + k - 1) // k
    blocks = [data[i * width:(i + 1) * width].ljust(width, b"\0") for i in range(k)]
    basis = tuple(range(k))
    parity = [combine(interpolate(basis, i), blocks) for i in range(k, k + m)]
    blocks.extend(parity)
    meta = dict(format=FORMAT, code=CODE, k=k, m=m, length=len(data), shard_length=width,
                sha256=checksum(data), shard_sha256=[checksum(b) for b in blocks])
    meta["manifest_sha256"] = checksum(canonical(meta))
    write_set(dest, meta, blocks)
    return dict(status="encoded", k=k, m=m, length=len(data), sha256=meta["sha256"],
                manifest_sha256=meta["manifest_sha256"])


def scan(archive, meta):
    good, missing, corrupt, unreadable = {}, [], [], []
    for i, expected in enumerate(meta["shard_sha256"]):
        try:
            path = archive / part(i)
            # Compare size first so oversized replacements do not consume extra memory.
            if path.lstat().st_size != meta["shard_length"]:
                corrupt.append(i)
                continue
            data = read_file(path, meta["shard_length"] + 1, True)
        except FileNotFoundError:
            missing.append(i)
            continue
        except (ValueError, IsADirectoryError):
            corrupt.append(i)
            continue
        except OSError as error:
            if error.errno in (errno.EACCES, errno.EPERM, errno.EIO):
                unreadable.append(i)
                continue
            if error.errno == errno.ELOOP:
                corrupt.append(i)
                continue
            raise
        if len(data) == meta["shard_length"] and checksum(data) == expected:
            good[i] = data
        else:
            corrupt.append(i)
    return good, missing, corrupt, unreadable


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
    basis = [good[i] for i in nodes]
    # Validate even surplus, checksum-valid parity against the unique polynomial.
    blocks = [good[i] if i in nodes else combine(interpolate(nodes, i), basis)
              for i in range(k + m)]
    for i, data in enumerate(blocks):
        if checksum(data) != meta["shard_sha256"][i]:
            raise ValueError(f"codeword inconsistent with manifest at shard {i}")
    padded = b"".join(blocks[:k])
    length = meta["length"]
    payload = padded[:length]
    if checksum(payload) != meta["sha256"] or any(padded[length:]):
        raise ValueError("payload SHA-256 or zero padding inconsistent with manifest")
    if action == "repair":
        write_set(dest, meta, blocks)
    else:
        publish_file(dest, payload)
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
