"""Portable base-table import, numbered transaction records, and checkpoints."""
import csv
import hashlib
import json
import os
import tempfile
from pathlib import Path

from delta import View


def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read_json(text):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"JSON 字段重复 {key!r}")
            obj[key] = value
        return obj
    return json.loads(text, object_pairs_hook=unique)


def rows(index):
    return [[key, val, n] for key, bucket in sorted(index.items())
            for val, n in sorted(bucket.items())]


def tables(view):
    return {"left": rows(view.left), "right": rows(view.right)}


def save(path, view, seq):
    state = {"format": "delta-choir/1", "seq": seq, "tables": tables(view)}
    envelope = dict(state, sha256=hashlib.sha256(canonical(state).encode("ascii")).hexdigest())
    # Same directory keeps replace atomic if replay or serialization fails.
    data = json.dumps(envelope, ensure_ascii=True, indent=2) + "\n"
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", delete=False,
                                         dir=path.parent, prefix=".choir-") as stream:
            tmp_name = stream.name
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, path)
    finally:
        if tmp_name is not None:
            Path(tmp_name).unlink(missing_ok=True)


def load(path):
    with path.open(encoding="utf-8") as f:
        state = read_json(f.read())
    if not isinstance(state, dict) or set(state) != {"format", "seq", "tables", "sha256"}:
        raise ValueError("快照字段错误")
    signature = state.pop("sha256")
    if hashlib.sha256(canonical(state).encode("ascii")).hexdigest() != signature:
        raise ValueError("快照 SHA-256 不匹配")
    seq = state["seq"]
    if state["format"] != "delta-choir/1" or type(seq) is not int or seq < 0:
        raise ValueError("快照格式或序号无效")
    data = state["tables"]
    if not isinstance(data, dict) or set(data) != {"left", "right"}:
        raise ValueError("快照缺少原表")
    changes = []
    for side, records in data.items():
        if not isinstance(records, list):
            raise ValueError("快照行必须是数组")
        seen = set()
        for row in records:
            if not isinstance(row, list) or len(row) != 3:
                raise ValueError("快照行必须有三个字段")
            key, val, n = row
            if not isinstance(key, str) or not isinstance(val, str) or type(n) is not int or n < 1:
                raise ValueError("快照行必须有字符串键值和正整数重数")
            if (key, val) in seen:
                raise ValueError(f"快照行重复 {(key, val)!r}")
            seen.add((key, val))
            changes.append(dict(side=side, key=key, value=val, weight=n))
    view = View()
    view.commit(changes)
    return seq, view


def from_csv(path):
    view = View()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, []) != ["side", "key", "value", "count"]:
            raise ValueError("CSV 首行须为 side,key,value,count")
        changes = []
        for row in reader:
            if len(row) != 4:
                raise ValueError(f"CSV 行 {reader.line_num} 应有四列")
            side, key, val, n = row
            if side not in ("left", "right") or not n.isascii() or not n.isdecimal() or int(n) < 1:
                raise ValueError(f"CSV 行 {reader.line_num} 需要 left/right 与正整数 count")
            changes.append(dict(side=side, key=key, value=val, weight=int(n)))
    view.commit(changes)
    return view


def read_transaction(text, wanted):
    record = read_json(text)
    if not isinstance(record, dict) or set(record) != {"seq", "changes"}:
        raise ValueError("事务字段须为 seq 和 changes")
    if type(record["seq"]) is not int or record["seq"] != wanted:
        raise ValueError(f"需要连续序号 {wanted}，收到 {record['seq']!r}")
    if not isinstance(record["changes"], list):
        raise ValueError("changes 须为数组")
    return record["changes"]
