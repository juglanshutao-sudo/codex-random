"""Shared input boundary for undirected, unweighted named graphs."""
import json
from pathlib import Path
import unicodedata


class InputError(ValueError):
    pass


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise InputError(f"JSON 键重复 {key!r}")
            obj[key] = value
        return obj
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=unique)


def keys(value, expected, where):
    if not isinstance(value, dict) or set(value) != set(expected):
        raise InputError(f"{where} 需要且只接受字段 {', '.join(expected)}")


def array(value, where):
    if not isinstance(value, list):
        raise InputError(f"{where} 应为数组")
    return value


def names(value, where):
    result = array(value, where)
    if any(not isinstance(v, str) or not v.strip() or
           any(unicodedata.category(ch).startswith("C") for ch in v) for v in result):
        raise InputError(f"{where} 中姓名须为可显示的非空字符串")
    if len(set(result)) != len(result):
        raise InputError(f"{where} 中姓名重复")
    return result


def parse_graph(data):
    keys(data, ("vertices", "edges"), "图")
    vertices = sorted(names(data["vertices"], "vertices"))
    neighbors = {v: set() for v in vertices}
    for i, pair in enumerate(array(data["edges"], "edges")):
        if not isinstance(pair, list) or len(pair) != 2:
            raise InputError(f"edges[{i}] 需要两个端点")
        a, b = pair
        if not all(isinstance(v, str) and v in neighbors for v in pair):
            raise InputError(f"edges[{i}] 端点未登记在 vertices")
        if a == b:
            raise InputError(f"edges[{i}] 出现自环")
        if b in neighbors[a]:
            raise InputError(f"edges[{i}] 出现重复无向边")
        neighbors[a].add(b)
        neighbors[b].add(a)
    return neighbors
