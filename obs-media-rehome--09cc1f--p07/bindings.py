"""Translate reusable source identities and legacy positions to this document."""
from collections import Counter
import re

from paths import old_path


POINTER = re.compile(r"/sources/(0|[1-9][0-9]*)/settings/(file|local_file)\Z")


def anchor(item):
    keys = set(item) - {"old", "new"}
    if keys == {"pointer"}:
        match = POINTER.fullmatch(item["pointer"]) if isinstance(item["pointer"], str) else None
        if not match:
            raise ValueError("旧规则的 pointer 必须指向受支持的原生属性")
        return "pointer", item["pointer"], match[2]
    if keys == {"uuid", "field"} and isinstance(item["uuid"], str) and item["uuid"].strip():
        if item["field"] in ("file", "local_file"):
            return "uuid", item["uuid"], item["field"]
    raise ValueError("绑定需要 uuid + field，或兼容格式 pointer")


def bind_positions(rules, sources):
    positions = {}
    uuids = {}
    values = Counter()
    for i, source in enumerate(sources):
        if not isinstance(source, dict):
            continue
        uid = source.get("uuid")
        if isinstance(uid, str):
            uuids.setdefault(uid, []).append(i)
        settings = source.get("settings")
        kind = source.get("id", source.get("versioned_id"))
        if not isinstance(settings, dict) or kind not in ("image_source", "ffmpeg_source"):
            continue
        field = "file" if kind == "image_source" else "local_file"
        value = settings.get(field)
        if isinstance(value, str):
            values[(field, old_path(value))] += 1

    legacy = Counter((f, old_path(old)) for (mode, _, f), (old, _) in rules.items() if mode == "pointer")
    for (mode, identity, field), (old, target) in rules.items():
        if mode == "uuid":
            indices = uuids.get(identity, [])
            if len(indices) != 1:
                raise ValueError(f"UUID 绑定已过期或源不唯一: {identity}")
            pointer = f"/sources/{indices[0]}/settings/{field}"
        else:
            key = (field, old_path(old))
            if values[key] > 1 or legacy[key] > 1:
                raise ValueError(f"旧指针规则的旧路径被多个源共用，需使用 UUID 重新确认: {old}")
            pointer = identity
        if pointer in positions:
            raise ValueError(f"多个绑定指向同一源属性: {pointer}")
        positions[pointer] = (old, target, mode)
    return positions
