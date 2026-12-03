"""Portable JSON input contract shared by the two command-line programs."""
import json
from pathlib import Path


def unique_members(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"重复 JSON 键 {key!r}")
        obj[key] = value
    return obj


def reject_constant(token):
    raise ValueError(f"非法 JSON 常量 {token}")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_members, parse_constant=reject_constant)


def graph_from(obj):
    if type(obj) is not dict or set(obj) != {"events", "edges"}:
        raise ValueError("模型必须有 events、edges 两项")
    events = obj["events"]
    if type(events) is not list or any(type(s) is not str or not s.strip() for s in events):
        raise ValueError("events 应为非空名称组成的数组；可使用空数组表示空图")
    if len(set(events)) != len(events):
        raise ValueError("事件名称必须唯一")
    if type(obj["edges"]) is not list:
        raise ValueError("edges 必须是数组")
    position = {name: i for i, name in enumerate(events)}
    edges = set()
    for pair in obj["edges"]:
        if type(pair) is not list or len(pair) != 2 or any(type(x) is not str or x not in position for x in pair):
            raise ValueError(f"每条边须连接两个已声明的事件：{pair!r}")
        edges.add(tuple(position[x] for x in pair))
    return events, sorted(edges)


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))
