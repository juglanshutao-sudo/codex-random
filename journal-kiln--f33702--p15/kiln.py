"""Journal Kiln v1. Cooperating processes on a local POSIX filesystem."""
import argparse
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
import fcntl
import json
import os
from pathlib import Path
import stat
import struct
import sys
import tempfile
import zlib

from prefix import possible

HEADER = struct.Struct(">4sQII")
WORD = struct.Struct(">I")
FOOTER = struct.Struct(">4sQI")
MAX_PAYLOAD = 1 << 20
RESERVED = ".kiln-"
MIN_PAYLOAD = len(b'[["del","a"]]')


def validate(ops):
    if not isinstance(ops, list) or not ops:
        raise ValueError("a transaction must be a nonempty array")
    for op in ops:
        if not isinstance(op, list) or not all(isinstance(x, str) for x in op):
            raise ValueError("an operation must be an array of strings")
        if not ((len(op) == 3 and op[0] == "set") or (len(op) == 2 and op[0] == "del")):
            raise ValueError("use [set, key, value] or [del, key]")
        if not op[1]:
            raise ValueError("empty key")
        for token in op[1:]:
            token.encode("utf-8")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def frame(seq, payload):
    header = HEADER.pack(b"JKT1", seq, len(payload), zlib.crc32(payload))
    crc = zlib.crc32(header)
    return header + WORD.pack(crc) + payload + FOOTER.pack(b"JEND", seq, crc)


@dataclass
class Replay:
    status: str = "clean"
    valid_end: int = 0
    file_bytes: int = 0
    fault_at: int | None = None
    reason: str = ""
    boundaries: list = field(default_factory=list)
    state: dict = field(default_factory=dict)


def replay(source):
    """Replay from the start, retaining only committed operations in state."""
    result = Replay(file_bytes=os.fstat(source.fileno()).st_size)

    def stop(status, where, why):
        result.status, result.fault_at, result.reason = status, where, why
        return result

    while result.valid_end < result.file_bytes:
        start = result.valid_end
        seq = len(result.boundaries) + 1
        raw = source.read(HEADER.size + WORD.size)
        prefix = struct.pack(">4sQ", b"JKT1", seq)
        if not raw.startswith(prefix[:len(raw)]):
            return stop("corrupt", start, "unexpected header signature or transaction number")
        if len(raw) < HEADER.size:
            # Incomplete big-endian length fields constrain an interval.
            part = raw[len(prefix):len(prefix) + WORD.size]
            lowest = int.from_bytes(part.ljust(WORD.size, b"\0"), "big")
            highest = int.from_bytes(part.ljust(WORD.size, b"\xff"), "big")
            if lowest > MAX_PAYLOAD or highest < MIN_PAYLOAD:
                return stop("corrupt", start, "impossible partial payload length")
            return stop("torn_tail", start, "short transaction header")
        header, seen_crc = raw[:HEADER.size], raw[HEADER.size:]
        _, _, length, body_crc = HEADER.unpack(header)
        crc = zlib.crc32(header)
        if not WORD.pack(crc).startswith(seen_crc) or not MIN_PAYLOAD <= length <= MAX_PAYLOAD:
            return stop("corrupt", start, "bad header CRC or payload length")
        if len(seen_crc) < WORD.size:
            return stop("torn_tail", start, "short header checksum")
        body_at = source.tell()
        payload = source.read(length)
        if len(payload) < length:
            if not possible(payload, length, body_crc):
                return stop("corrupt", body_at, "operation prefix contradicts declared length, grammar or checksum")
            return stop("torn_tail", body_at, "short transaction payload")
        if zlib.crc32(payload) != body_crc:
            return stop("corrupt", body_at, "bad payload CRC")
        try:
            ops = json.loads(payload.decode("utf-8"))
            validate(ops)
            if encode(ops) != payload:
                raise ValueError("noncanonical encoding")
        except (ValueError, RecursionError) as error:
            return stop("corrupt", body_at, "invalid operation payload: " + str(error))
        mark_at = source.tell()
        commit = FOOTER.pack(b"JEND", seq, crc)
        seen = source.read(FOOTER.size)
        if not commit.startswith(seen):
            return stop("corrupt", mark_at, "commit signature or header binding mismatch")
        if len(seen) < FOOTER.size:
            return stop("torn_tail", mark_at, "short commit marker")
        for op in ops:
            if op[0] == "set":
                result.state[op[1]] = op[2]
            else:
                result.state.pop(op[1], None)
        result.valid_end = source.tell()
        result.boundaries.append(result.valid_end)
    return result


@contextmanager
def locked(path, exclusive):
    path = Path(path)
    if path.name.startswith(RESERVED):
        raise ValueError("reserved journal filename")
    sidecar = path.with_name(RESERVED + path.name + ".lock")
    with sidecar.open("a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH)
        try:
            info = path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("journal must be a directly named, single-link regular file")
        yield path


def inspect(path):
    with locked(path, False) as path, path.open("rb") as source:
        return replay(source)


def require_clean(result):
    if result.status != "clean":
        raise ValueError(f"{result.status} at {result.fault_at}: {result.reason}")


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def append(path, ops):
    validate(ops)
    payload = encode(ops)
    if len(payload) > MAX_PAYLOAD:
        raise ValueError("transaction payload exceeds 1 MiB")
    with locked(path, True) as path, path.open("a+b") as output:
        output.seek(0)
        old = replay(output)
        require_clean(old)
        seq = len(old.boundaries) + 1
        output.seek(0, os.SEEK_END)
        output.write(frame(seq, payload))
        output.flush()
        os.fsync(output.fileno())
        sync_directory(path.parent)
        return {"transaction": seq, "end": output.tell()}


def repair(path):
    with locked(path, True) as path, path.open("r+b") as output:
        old = replay(output)
        if old.status == "corrupt":
            require_clean(old)
        if old.status == "torn_tail":
            output.truncate(old.valid_end)
            output.flush()
            os.fsync(output.fileno())
        return {"kept_bytes": old.valid_end, "removed_bytes": old.file_bytes - old.valid_end}


def snapshot_payloads(state):
    parts = []
    size = 2
    for key in sorted(state):
        op = encode(["set", key, state[key]])
        extra = len(op) + bool(parts)
        if size + extra > MAX_PAYLOAD:
            yield b"[" + b",".join(parts) + b"]"
            parts, size = [], 2
        size += len(op) + bool(parts)
        parts.append(op)
    if parts:
        yield b"[" + b",".join(parts) + b"]"


def compact(path):
    with locked(path, True) as path:
        with path.open("rb") as source:
            old = replay(source)
            mode = stat.S_IMODE(os.fstat(source.fileno()).st_mode)
        require_clean(old)
        fd, temp = tempfile.mkstemp(prefix=RESERVED + "stage-", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as stage:
                os.fchmod(stage.fileno(), mode)
                for seq, payload in enumerate(snapshot_payloads(old.state), 1):
                    stage.write(frame(seq, payload))
                stage.flush()
                os.fsync(stage.fileno())
                size = stage.tell()
            os.replace(temp, path)
            sync_directory(path.parent)
        finally:
            Path(temp).unlink(missing_ok=True)
        return {"before_bytes": old.file_bytes, "after_bytes": size, "live_keys": len(old.state)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    for action in ("append", "inspect", "repair", "compact"):
        cmd = cmds.add_parser(action)
        cmd.add_argument("journal", type=Path)
        if action == "append":
            cmd.add_argument("batch", help="UTF-8 JSON operation array, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.action == "append":
            raw = sys.stdin.read() if args.batch == "-" else Path(args.batch).read_text(encoding="utf-8")
            output = append(args.journal, json.loads(raw))
        elif args.action == "inspect":
            result = inspect(args.journal)
            print(json.dumps(asdict(result), ensure_ascii=True, sort_keys=True))
            return {"clean": 0, "torn_tail": 3, "corrupt": 4}[result.status]
        elif args.action == "repair":
            output = repair(args.journal)
        else:
            output = compact(args.journal)
        print(json.dumps(output, sort_keys=True))
        return 0
    except (ValueError, OSError, RecursionError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
