"""Trace generator, strict exchange format, comparator and experiment counters."""
import csv
import hashlib
import math
import random
import struct
from collections import Counter

from engine import Store

FAMILIES = ("monotone", "uniform", "drift")
LIMIT = 2**32 - 1
CODES = {"PUT": 1, "DELETE": 2, "GET": 3}
FRAME = struct.Struct(">BII")


def generate(family, seed, n):
    rng = random.Random(seed)
    writes = 0
    for t in range(n):
        region = (t // 2048) % 4
        draw = rng.random()
        if draw < 0.36:
            if family == "monotone":
                index = writes
            elif family == "uniform":
                index = rng.randrange(1024)
            else:
                # A seeded random 32-key block then a backwards scan within it.
                if writes % 32 == 0:
                    block = rng.randrange(32)
                index = block * 32 + (31 - writes % 32)
            key = 2 * index
            writes += 1
            if draw < 0.07:
                yield "DELETE", key, None
            else:
                yield "PUT", key, rng.randrange(2**24)
        else:
            if family == "monotone":
                index = rng.randrange(max(0, writes - 768), max(1, writes))
            elif family == "drift" and rng.random() < 0.88:
                index = region * 256 + rng.randrange(256)
            else:
                index = rng.randrange(1024)
            yield "GET", 2 * index + int(rng.random() < 0.65), None


def uint(field):
    if not field or not field.isascii() or not field.isdecimal() or len(field) > 10:
        raise ValueError("expected uint32")
    value = int(field)
    if value > LIMIT:
        raise ValueError("uint32 overflow")
    return value


def read_trace(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["op", "key", "value"]:
        raise ValueError("line 1: expected op,key,value")
    try:
        for row in reader:
            try:
                op, raw_key, raw_value = row
                if op not in CODES:
                    raise ValueError("unrecognized operation")
                if op != "PUT" and raw_value != "":
                    raise ValueError("only PUT accepts a value")
                yield op, uint(raw_key), uint(raw_value) if op == "PUT" else None
            except ValueError as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from exc
    except csv.Error as exc:
        raise ValueError(f"line {reader.line_num}: {exc}") from exc


def digest(trace):
    h = hashlib.sha256()
    for op, key, value in trace:
        h.update(FRAME.pack(CODES[op], key, value or 0))
    return h.hexdigest()


def percentile(hist, pct):
    size = sum(hist.values())
    target = math.ceil(size * pct / 100)
    seen = 0
    for probes, count in sorted(hist.items()):
        seen += count
        if seen >= target:
            return probes
    return None


def replay(trace, policy, rows=64, grant=16384, log=None, bloom_bits=0):
    db = Store(rows, policy, log, bloom_bits)
    expected = {}
    hist = {"hit": Counter(), "miss": Counter()}
    writes = 0
    for i, (op, key, value) in enumerate(trace, 1):
        db.step = i
        if op == "GET":
            record, probes = db.lookup(key)
            visible = None if record is None or record[1] is None else record
            if visible != expected.get(key):
                raise AssertionError(f"GET at {i}: key {key}, got {visible}, expected {expected.get(key)}")
            category = "miss" if visible is None else "hit"
            hist[category][probes] += 1
            db.window.append(key if visible is None else None)
            db.emit("get", key=key, value=visible and visible[1], version=visible and visible[0], probes=probes)
        else:
            writes += 1
            expected[key] = None if op == "DELETE" else (i, value)
            db.write(key, i, value)
        if i % 128 == 0:
            db.tick(grant)
    result = dict(policy=policy, events=db.step, writes=writes, hits=sum(hist["hit"].values()),
                  misses=sum(hist["miss"].values()), end_mem=len(db.mem), end_l0=len(db.levels[0]),
                  end_l1=len(db.levels[1]))
    db.drain()
    actual = {k: v for run in db.levels[2] for k, v in run.data.items()}
    if actual != {k: v for k, v in expected.items() if v is not None}:
        raise AssertionError("canonical final map differs from reference")
    last = -1
    for run in db.levels[2]:
        if not (run.lo > last and 0 < len(run.data) <= rows and run.hi == max(run.data)):
            raise AssertionError("invalid bottom-level file boundary")
        last = run.hi
    visible_hash = hashlib.sha256()
    for key, (version, value) in sorted(actual.items()):
        visible_hash.update(struct.pack(">IQI", key, version, value))
    result.update(live=len(actual), final_sha256=visible_hash.hexdigest())
    for field in ("user_bytes", "online_flush", "online_read", "online_write", "drain_flush",
                  "drain_read", "drain_write", "canonical_read", "canonical_write", "grant",
                  "deferred", "pick_age", "obsolete", "tombstones_gc"):
        result[field] = db.stats[field]
    if bloom_bits:
        result["bloom_bits"] = bloom_bits
        for field in ("bloom_bytes_built", "bloom_checks", "bloom_negatives",
                      "bloom_false_positives", "bloom_true_positives"):
            result[field] = db.stats[field]
    written = sum(result[f] for f in ("online_flush", "online_write", "drain_flush", "drain_write", "canonical_write"))
    result["wa"] = written / result["user_bytes"] if writes else None
    for category, counts in hist.items():
        for pct in (50, 95, 99):
            result[f"{category}_p{pct}"] = percentile(counts, pct)
        total = sum(counts.values())
        result[f"{category}_mean"] = sum(k * v for k, v in counts.items()) / total if total else None
    if result["online_read"] > result["grant"] or db.levels[0] or db.levels[1] or db.mem:
        raise AssertionError("budget or debt invariant violated")
    return result
