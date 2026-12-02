"""Input and evidence formats shared between the producer and the checker."""
import hashlib
import json
from pathlib import Path

SCHEMA = "suffix-weft/1"


def reject_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"JSON 字段重复 {key!r}")
        obj[key] = value
    return obj


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=reject_duplicates)


def check_table(rows):
    if not isinstance(rows, list):
        raise ValueError("码表必须是含有 id 和 word 的行数组")
    table = {}
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", "word"}:
            raise ValueError(f"第 {n} 行需要 id 和 word 两个字段")
        name, word = row["id"], row["word"]
        if not isinstance(name, str) or not name or not isinstance(word, str):
            raise ValueError(f"第 {n} 行的 id 须为非空文本，word 须为文本")
        if any(0xd800 <= ord(char) <= 0xdfff for char in name + word):
            raise ValueError(f"第 {n} 行含孤立代理码点")
        if name in table:
            raise ValueError(f"第 {n} 行重复源符号 {name!r}")
        table[name] = word
    return dict(sorted(table.items()))


def identity(table):
    data = json.dumps(sorted(table.items()), ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def header(table, verdict):
    return {"format": SCHEMA, "table_sha256": identity(table), "verdict": verdict}
