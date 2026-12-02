"""Strict event ingestion. Recorded event order is the authoritative time order."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path


class HistoryError(ValueError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def same(a, b):
    # Python considers True == 1; the model's JSON values do not.
    return canonical(a) == canonical(b)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise HistoryError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def loads(text):
    def invalid(value):
        raise HistoryError(f"non-finite JSON number: {value}")
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=invalid)


def _json(value, depth=0):
    if depth > 80:
        raise HistoryError("JSON nesting exceeds 80 levels")
    if value is None or type(value) in (str, bool, int):
        return
    if type(value) is float:
        import math
        if not math.isfinite(value):
            raise HistoryError("non-finite number")
        return
    if type(value) is list:
        for x in value:
            _json(x, depth + 1)
        return
    if type(value) is dict and all(type(k) is str for k in value):
        for x in value.values():
            _json(x, depth + 1)
        return
    raise HistoryError("values must be JSON data with string object keys")


def snapshot_json(value):
    """Validate and detach a JSON value; no caller-owned containers survive.

    A serialization round trip deliberately avoids arbitrary __deepcopy__ hooks
    and rejects non-JSON values instead of silently changing their types.
    """
    try:
        _json(value)
        return loads(canonical(value))
    except (ValueError, TypeError, RecursionError) as exc:
        raise HistoryError(f"cannot snapshot JSON value: {exc}") from exc


def _fields(record, required, optional=()):
    if not isinstance(record, dict):
        raise HistoryError("each record must be a JSON object")
    missing = set(required) - record.keys()
    extra = record.keys() - set(required) - set(optional)
    if missing:
        raise HistoryError(f"missing fields: {', '.join(sorted(missing))}")
    if extra:
        raise HistoryError(f"unexpected fields: {', '.join(sorted(extra))}")


@dataclass(frozen=True)
class Operation:
    id: str
    client: str
    name: str
    args: dict
    call: int
    end: int | None
    terminal: int | None
    status: str
    result: object

    @property
    def pending(self):
        return self.end is None


@dataclass(frozen=True)
class History:
    records: tuple
    operations: tuple

    @property
    def meta(self):
        return self.records[0]

    @property
    def digest(self):
        return sha256(canonical(self.records).encode()).hexdigest()

    def subset(self, ids):
        ids = set(ids)
        return parse_records([self.meta] + [r for r in self.records[1:] if r["id"] in ids])

    def write(self, path):
        from .io import write_text
        write_text(path, "".join(canonical(r) + "\n" for r in self.records))


def parse_records(records, max_operations=2000):
    records = list(records)
    if not records:
        raise HistoryError("history is empty; first record must be meta")
    if len(records) > max_operations * 2 + 1:
        raise HistoryError(f"history exceeds event limit for {max_operations} operations")
    for record in records:
        _json(record)
    meta = records[0]
    _fields(meta, ("type", "format", "model", "initial", "clock"), ("description",))
    if meta["type"] != "meta" or meta["format"] != "history-witness/v1":
        raise HistoryError("first record must declare format history-witness/v1")
    if not isinstance(meta["model"], str) or not meta["model"]:
        raise HistoryError("model must be a nonempty string")
    if meta["clock"] not in ("logical", "monotonic_ns"):
        raise HistoryError("clock must be logical or monotonic_ns from one shared clock")
    calls, completions, active, crashed = {}, {}, {}, set()
    last_time = -1
    for i, r in enumerate(records[1:], 1):
        try:
            if not isinstance(r, dict):
                raise HistoryError("event must be an object")
            kind = r.get("type")
            base = ("type", "id", "client", "time")
            if kind == "invoke":
                _fields(r, base + ("op", "args"), ("note",))
            elif kind == "ok":
                _fields(r, base + ("result",), ("note",))
            elif kind in ("fail", "info"):
                _fields(r, base, ("reason", "note"))
            else:
                raise HistoryError("event type must be invoke, ok, fail or info")
            for f in ("id", "client"):
                if type(r[f]) is not str or not r[f] or len(r[f]) > 256:
                    raise HistoryError(f"{f} must be a nonempty string of at most 256 characters")
            if type(r["time"]) is not int or r["time"] < 0:
                raise HistoryError("time must be a nonnegative integer")
            if r["time"] < last_time:
                raise HistoryError("timestamps decrease; do not merge unsynchronized clocks")
            last_time = r["time"]
            oid, client = r["id"], r["client"]
            if kind == "invoke":
                if oid in calls:
                    raise HistoryError(f"duplicate invocation id {oid!r}")
                if client in active or client in crashed:
                    raise HistoryError(f"client {client!r} has unresolved call; use a new logical client")
                if type(r["op"]) is not str or not r["op"] or type(r["args"]) is not dict:
                    raise HistoryError("op must be a name and args must be an object")
                calls[oid] = (i, r)
                active[client] = oid
                if len(calls) > max_operations:
                    raise HistoryError(f"history exceeds {max_operations} operations")
            else:
                if oid not in calls or active.get(client) != oid or oid in completions:
                    raise HistoryError(f"unmatched or repeated response for {oid!r}/{client!r}")
                completions[oid] = (i, r)
                del active[client]
                if kind == "info":
                    crashed.add(client)
        except HistoryError as exc:
            raise HistoryError(f"event {i}: {exc}") from exc
    ops = []
    for oid, (i, call) in calls.items():
        end_index, response = completions.get(oid, (None, {}))
        kind = response.get("type", "pending")
        end = end_index if kind in ("ok", "fail") else None
        ops.append(Operation(oid, call["client"], call["op"], call["args"], i, end,
                             end_index, kind, response.get("result")))
    return History(tuple(records), tuple(ops))


def read_history(path, max_bytes=16 * 1024 * 1024, max_operations=2000):
    records, size = [], 0
    with Path(path).open("rb") as stream:
        line_no = 0
        while raw := stream.readline(1024 * 1024 + 1):
            line_no += 1
            size += len(raw)
            if len(raw) > 1024 * 1024 or size > max_bytes:
                raise HistoryError("history exceeds 1 MiB per line or 16 MiB total input limit")
            if not raw.strip():
                continue
            try:
                records.append(loads(raw.decode("utf-8")))
            except (ValueError, UnicodeError, RecursionError) as exc:
                raise HistoryError(f"line {line_no}: {exc}") from exc
            if len(records) > 2 * max_operations + 1:
                raise HistoryError("too many input records")
    return parse_records(records, max_operations)
