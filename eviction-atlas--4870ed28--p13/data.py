"""Input and report serialization shared by producer and independent consumer."""
import hashlib
import json
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    def object_pairs(pairs):
        result = {}
        for name, value in pairs:
            require(name not in result, f"重复的 JSON 字段 {name!r}")
            result[name] = value
        return result

    if path == "-":
        return json.load(sys.stdin, object_pairs_hook=object_pairs)
    with open(path, encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=object_pairs)


def instance(obj):
    require(type(obj) is dict and set(obj) == {"slots", "keys"}, "输入需要 slots、keys 两个字段")
    slots = obj["slots"]
    require(type(slots) is int and slots >= 0, "slots 须为非负整数")
    require(type(obj["keys"]) is list, "keys 须为数组")
    edges = {}
    for i, row in enumerate(obj["keys"], 1):
        require(type(row) is dict and set(row) == {"id", "at"}, f"第 {i} 键需要 id、at")
        key, pair = row["id"], row["at"]
        require(type(key) is str and key and key not in edges, f"第 {i} 个 id 须为唯一非空字符串")
        require(type(pair) is list and len(pair) == 2 and
                all(type(s) is int and 0 <= s < slots for s in pair),
                f"第 {i} 键需要两个范围 [0,{slots}) 内的整数地址")
        edges[key] = tuple(pair)
    return slots, edges


def fingerprint(obj):
    wire = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(wire.encode("ascii")).hexdigest()


def positions(table):
    return [{"slot": s, "key": table[s]} for s in sorted(table)]
