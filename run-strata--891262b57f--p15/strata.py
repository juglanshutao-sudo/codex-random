"""A local, single-owner sorted-run storage laboratory."""
import argparse
import copy
import fcntl
import hashlib
import heapq
import itertools
import json
import os
import re
import sys
from contextlib import ExitStack
from pathlib import Path


def encoded(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"), sort_keys=True).encode("ascii")


def packed(obj):
    data = encoded(obj)
    return encoded({"data": obj, "sha256": hashlib.sha256(data).hexdigest()}) + b"\n"


def unpack(line):
    frame = json.loads(line)
    if not isinstance(frame, dict) or set(frame) != {"data", "sha256"}:
        raise ValueError("invalid disk frame")
    data = frame["data"]
    if hashlib.sha256(encoded(data)).hexdigest() != frame["sha256"]:
        raise ValueError("disk checksum mismatch")
    return data


def sync_directory(path):
    fd = os.open(path, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def is_text(value):
    if not isinstance(value, str):
        return False
    try:
        value.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def validate(op):
    if not isinstance(op, dict) or not isinstance(op.get("op"), str):
        raise ValueError("operation must be an object with a string op")
    name = op["op"]
    fields = {"put": {"key", "value"}, "delete": {"key"}, "get": {"key"},
              "scan": set(), "compact": set(), "flush": set(), "inspect": set()}
    optional = {"scan": {"start", "end"}, "compact": {"count"}}
    if name not in fields:
        raise ValueError(f"unknown operation {name!r}")
    actual = set(op) - {"op"}
    if not fields[name] <= actual <= fields[name] | optional.get(name, set()):
        raise ValueError(f"invalid fields for {name}: {sorted(actual)}")
    for field in actual - {"count"}:
        if not is_text(op[field]):
            raise ValueError(f"{field} must be a UTF-8 string")
    if "count" in op and (type(op["count"]) is not int or op["count"] < 1):
        raise ValueError("count must be a positive integer")
    if name == "scan" and "start" in op and "end" in op and op["start"] > op["end"]:
        raise ValueError("scan start exceeds end")
    return op


def merged(sources):
    ordered = heapq.merge(*sources, key=lambda r: r[0])
    for _, versions in itertools.groupby(ordered, key=lambda r: r[0]):
        yield max(versions, key=lambda r: r[1])


def in_range(key, start, end):
    return (start is None or start <= key) and (end is None or key < end)


RUN_NAME = re.compile(r"table-[0-9]{8,}\.jsonl")
COUNTERS = ("payload_bytes", "wal_bytes", "flush_bytes", "merge_bytes", "lookup_probes",
            "scan_probes", "records_read", "wal_recovered", "torn_tail_bytes")


class Store:
    """Use from one thread in a context manager. All opens take an exclusive lock."""

    def __init__(self, root, flush_keys=None, fan_in=None, fault=lambda stage: None):
        self.root = Path(root)
        self.fault = fault
        self.metrics = dict.fromkeys(COUNTERS, 0)
        self.events = []
        self.mem = {}
        self.failed = False
        for name, value, minimum in (("flush_keys", flush_keys, 1), ("fan_in", fan_in, 2)):
            if value is not None and (type(value) is not int or value < minimum):
                raise ValueError(f"{name} must be an integer >= {minimum}")
        if not self.root.exists():
            self.root.mkdir()
            sync_directory(self.root.parent)
        self.lock = (self.root / "LOCK").open("ab")
        try:
            try:
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as e:
                raise ValueError("database is already open") from e
            manifest = self.root / "MANIFEST"
            self.wal = self.root / "WAL"
            if not manifest.exists():
                if any(p.name not in {"LOCK", ".manifest-next", "WAL"} for p in self.root.iterdir()) or (
                        self.wal.exists() and self.wal.stat().st_size):
                    raise ValueError("missing MANIFEST in a nonempty directory")
                with self.wal.open("ab") as f:
                    os.fsync(f.fileno())
                sync_directory(self.root)
                self._publish({"format": 1, "flush_keys": flush_keys or 8, "fan_in": fan_in or 4,
                               "checkpoint": 0, "next_id": 1, "runs": []})
            self.state = unpack(manifest.read_bytes())
            if self.state["format"] != 1:
                raise ValueError("unsupported database format")
            for name, value in (("flush_keys", flush_keys), ("fan_in", fan_in)):
                if value is not None and value != self.state[name]:
                    raise ValueError(f"stored {name} differs")
            active = set()
            for table in self.state["runs"]:
                name = table["file"]
                if not RUN_NAME.fullmatch(name) or name in active:
                    raise ValueError("bad table name in MANIFEST")
                active.add(name)
                with (self.root / name).open("rb") as source:
                    digest = hashlib.file_digest(source, "sha256").hexdigest()
                if digest != table["sha256"]:
                    raise ValueError(f"table checksum mismatch: {name}")
            self.seq = self.state["checkpoint"]
            if not self.wal.exists():
                raise ValueError("missing WAL")
            self._recover()
            for p in self.root.iterdir():
                if (RUN_NAME.fullmatch(p.name) and p.name not in active) or p.name in {
                        ".manifest-next", ".table-next"}:
                    p.unlink()
        except BaseException:
            self.lock.close()
            raise

    def _recover(self):
        prev = None
        with self.wal.open("r+b") as source:
            while True:
                offset = source.tell()
                line = source.readline()
                if not line:
                    break
                if not line.endswith(b"\n"):
                    source.truncate(offset)
                    os.fsync(source.fileno())
                    self.metrics["torn_tail_bytes"] = len(line)
                    break
                key, seq, val = unpack(line)
                if not is_text(key) or type(seq) is not int or seq < 1 or (val is not None and not is_text(val)):
                    raise ValueError("invalid WAL record")
                if (prev is not None and seq != prev + 1) or seq > self.seq + 1:
                    raise ValueError("WAL sequence gap")
                prev = seq
                if seq > self.state["checkpoint"]:
                    self.seq = seq
                    self.mem[key] = [key, seq, val]
                    self.metrics["wal_recovered"] += 1

    def _publish(self, state):
        tmp = self.root / ".manifest-next"
        with tmp.open("wb") as f:
            f.write(packed(state))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.root / "MANIFEST")
        sync_directory(self.root)
        self.state = state

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.lock.close()

    def _table(self, rows, level, metric):
        name = f"table-{self.state['next_id']:08d}.jsonl"
        tmp = self.root / ".table-next"
        digest = hashlib.sha256()
        count = size = 0
        low = high = None
        with tmp.open("wb") as f:
            for row in rows:
                raw = encoded(row) + b"\n"
                digest.update(raw)
                f.write(raw)
                size += len(raw)
                if not count:
                    low = row[0]
                high = row[0]
                count += 1
            f.flush()
            os.fsync(f.fileno())
        if not count:
            tmp.unlink()
            return None
        os.replace(tmp, self.root / name)
        sync_directory(self.root)
        self.metrics[metric] += size
        return {"file": name, "level": level, "count": count, "min": low, "max": high,
                "bytes": size, "sha256": digest.hexdigest()}

    def _mutate(self, key, val):
        row = [key, self.seq + 1, val]
        raw = packed(row)
        with self.wal.open("ab") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        self.fault("write.wal")
        self.seq = row[1]
        self.mem[key] = row
        self.metrics["payload_bytes"] += len(key.encode()) + (len(val.encode()) if val is not None else 0)
        self.metrics["wal_bytes"] += len(raw)
        if len(self.mem) >= self.state["flush_keys"]:
            self._flush()
        return self.seq

    def _flush(self):
        if not self.mem:
            return
        rows = (self.mem[k] for k in sorted(self.mem))
        table = self._table(rows, 0, "flush_bytes")
        self.fault("flush.table")
        self._publish(dict(self.state, runs=[table, *self.state["runs"]], checkpoint=self.seq,
                           next_id=self.state["next_id"] + 1))
        self.fault("flush.manifest")
        self.mem.clear()
        with self.wal.open("wb") as f:
            os.fsync(f.fileno())
        self.fault("flush.wal")
        self.events.append({"kind": "flush", "output": table["file"], "bytes": table["bytes"]})
        n = self.state["fan_in"]
        while len(self.state["runs"]) >= n:
            young = self.state["runs"][:n]
            if any(t["level"] != young[0]["level"] for t in young):
                break
            self._compact(n)

    def _rows(self, f, query=False):
        for line in f:
            if query:
                self.metrics["records_read"] += 1
            yield json.loads(line)

    def _compact(self, count=None):
        tables = self.state["runs"]
        if not tables:
            return
        count = min(len(tables), count or len(tables))
        chosen, older = tables[:count], tables[count:]
        with ExitStack() as stack:
            sources = [self._rows(stack.enter_context((self.root / t["file"]).open("rb"))) for t in chosen]
            rows = (r for r in merged(sources) if older or r[2] is not None)
            level = max(t["level"] for t in chosen) + 1
            out = self._table(rows, level, "merge_bytes")
        self.fault("compact.table")
        self._publish(dict(self.state, runs=([out] if out else []) + older,
                           next_id=self.state["next_id"] + int(out is not None)))
        self.fault("compact.manifest")
        for t in chosen:
            (self.root / t["file"]).unlink()
        sync_directory(self.root)
        self.fault("compact.retired")
        self.events.append({"kind": "compact", "inputs": [t["file"] for t in chosen],
                            "output": out["file"] if out else None, "older_runs": len(older),
                            "input_rows": sum(t["count"] for t in chosen),
                            "output_rows": out["count"] if out else 0})

    def _get(self, key):
        if key in self.mem:
            return self.mem[key][2]
        for t in self.state["runs"]:
            if t["min"] <= key <= t["max"]:
                self.metrics["lookup_probes"] += 1
                with (self.root / t["file"]).open("rb") as f:
                    for k, _, val in self._rows(f, True):
                        if k == key:
                            return val
                        if k > key:
                            break
        return None

    def _scan(self, start, end):
        if start is not None and start == end:
            return []
        with ExitStack() as stack:
            sources = [(self.mem[k] for k in sorted(self.mem) if in_range(k, start, end))]
            for t in self.state["runs"]:
                if (start is None or start <= t["max"]) and (end is None or t["min"] < end):
                    self.metrics["scan_probes"] += 1
                    f = stack.enter_context((self.root / t["file"]).open("rb"))
                    sources.append(self._rows(f, True))
            result = []
            for k, _, val in merged(sources):
                if end is not None and k >= end:
                    break
                if in_range(k, start, end) and val is not None:
                    result.append([k, val])
            return result

    def apply(self, op):
        if self.lock.closed or self.failed:
            raise ValueError("store is closed or needs recovery")
        validate(op)
        name = op["op"]
        try:
            if name in {"put", "delete"}:
                return self._mutate(op["key"], op.get("value"))
            if name == "get":
                return self._get(op["key"])
            if name == "scan":
                return self._scan(op.get("start"), op.get("end"))
            if name == "flush":
                return self._flush()
            if name == "compact":
                return self._compact(op.get("count"))
            return {**copy.deepcopy(self.state), "seq": self.seq, "buffered_keys": len(self.mem)}
        except BaseException:
            self.failed = True
            raise


def load_trace(path):
    ops = []
    with Path(path).open(encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.strip():
                try:
                    ops.append(validate(json.loads(line)))
                except ValueError as e:
                    raise ValueError(f"{path}:{n}: {e}") from e
    return ops


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", help="database directory")
    parser.add_argument("--flush-keys", type=int)
    parser.add_argument("--fan-in", type=int)
    sub = parser.add_subparsers(dest="op", required=True)
    for name in ("put", "delete", "get", "scan", "flush", "compact", "inspect", "replay"):
        cmd = sub.add_parser(name)
        if name in {"put", "delete", "get"}:
            cmd.add_argument("key")
        if name == "put":
            cmd.add_argument("value")
        if name == "scan":
            cmd.add_argument("--start")
            cmd.add_argument("--end")
        if name == "compact":
            cmd.add_argument("--count", type=int)
        if name == "replay":
            cmd.add_argument("trace")
    args = vars(parser.parse_args())
    db, threshold, fan = (args.pop(k) for k in ("db", "flush_keys", "fan_in"))
    try:
        ops = load_trace(args["trace"]) if args["op"] == "replay" else [
            validate({k: v for k, v in args.items() if v is not None})]
        with Store(db, threshold, fan) as store:
            results = [{"index": n, "op": op["op"], "result": store.apply(op)} for n, op in enumerate(ops, 1)]
            print(json.dumps({"results": results, "events": store.events, "metrics": store.metrics},
                             ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"strata: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
