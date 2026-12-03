#!/usr/bin/env python3
"""Audit and relink native image and local media sources in an OBS collection."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path, PureWindowsPath
import re
import sys
import tempfile

from bindings import anchor, bind_positions
from paths import Inventory, in_roots, mapped_target, old_path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复 JSON 键: {key}")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError(f"JSON 数字无效: {value}")


def read_document(path):
    raw = path.read_bytes()
    doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                     parse_constant=reject_constant)
    if not isinstance(doc, dict):
        raise ValueError(f"需要 JSON 对象: {path}")
    return doc, raw


def local_path(base, value):
    if not isinstance(value, str) or not value:
        raise ValueError("规则中的目标路径必须是非空字符串")
    return (base / value).resolve()


def parse_config(config, inventory):
    if config is None:
        return [], {}
    data, _ = read_document(config)
    if set(data) - {"mappings", "bindings"}:
        raise ValueError("规则的顶层字段仅为 mappings 和 bindings")
    mappings = []
    bindings = {}
    for key in ("mappings", "bindings"):
        items = data.get(key, [])
        if not isinstance(items, list):
            raise ValueError(f"{key} 必须是数组")
        for item in items:
            if not isinstance(item, dict) or not {"old", "new"} <= set(item):
                raise ValueError(f"{key} 规则需要 old、new")
            if key == "mappings" and set(item) != {"old", "new"}:
                raise ValueError("目录映射字段应为 old、new")
            if not isinstance(item["old"], str) or not item["old"]:
                raise ValueError("规则中的 old 必须为非空字符串")
            new = local_path(config.parent, item["new"])
            if not in_roots(new, inventory.roots):
                raise ValueError(f"规则目标超出媒体根: {new}")
            if key == "mappings":
                prefix = old_path(item["old"])
                if not prefix.is_absolute() or ".." in prefix.parts:
                    raise ValueError(f"旧目录需要绝对路径: {prefix}")
                if any(p == prefix for p, _ in mappings):
                    raise ValueError(f"重复的目录映射: {prefix}")
                if not new.is_dir():
                    raise ValueError(f"映射目标目录不存在: {new}")
                mappings.append((prefix, new))
            else:
                identity = anchor(item)
                if identity in bindings:
                    raise ValueError(f"重复的绑定: {identity}")
                if not inventory.verified(new):
                    raise ValueError(f"绑定没有指向可用的媒体文件: {new}")
                bindings[identity] = (item["old"], new)
    return mappings, bindings


def select_path(value, record, inventory, mappings, binding):
    path = old_path(value)
    if re.match(r"^[a-z][a-z0-9+.-]*:", value, re.I) and not re.match(r"^[a-z]:", value, re.I):
        record["status"] = "external"
        return
    if ".." in path.parts or (isinstance(path, PureWindowsPath) and path.anchor and not path.is_absolute()):
        record["status"] = "unsupported_path"
        if binding is None:
            return
    if binding is not None:
        expected, new, mode = binding
        record["binding_anchor"] = mode
        if value == str(new):
            record["status"] = "existing"
            return
        if value != expected:
            raise ValueError(f"过期的绑定 {record['pointer']}: 当前值与 old 不符")
        record.update(status="bound", new=str(new))
        return
    host_path = Path(value)
    exists = host_path.is_absolute() and host_path.is_file()
    if exists and any(host_path.resolve().is_relative_to(target) for _, target in mappings):
        record["status"] = "existing"
        return
    mapped = mapped_target(path, mappings)
    if mapped is not None:
        record["attempted_mapping"] = str(mapped)
        if inventory.verified(mapped):
            record.update(status="mapped", new=str(mapped))
            return
    if exists:
        record["status"] = "existing"
        return
    score, candidates = inventory.candidates(path)
    record["suffix_components"] = score
    record["candidates"] = [str(candidate) for candidate in candidates]
    if len(candidates) == 1:
        record.update(status="matched", new=str(candidates[0]))
    else:
        record["status"] = "ambiguous" if candidates else "missing"


def migrate(collection, inventory, mappings, bindings):
    sources = collection.get("sources")
    if not isinstance(sources, list):
        raise ValueError("集合必须含原生的 sources 数组")
    bindings = bind_positions(bindings, sources)
    unused = set(bindings)
    entries = []
    for index, source in enumerate(sources):
        record = {"source_index": index}
        entries.append(record)
        if not isinstance(source, dict):
            record["status"] = "unsupported_source"
            continue
        kind = source.get("id", source.get("versioned_id"))
        record.update(name=source.get("name"), uuid=source.get("uuid"), kind=kind)
        if kind not in ("ffmpeg_source", "image_source"):
            record["status"] = "unsupported_source"
            continue
        settings = source.get("settings")
        if not isinstance(settings, dict):
            record["status"] = "invalid_settings"
            continue
        if kind == "ffmpeg_source":
            local = settings.get("is_local_file", True)
            if local is False or ("is_local_file" not in settings and settings.get("input")):
                record["status"] = "external"
                continue
            if local is not True:
                record["status"] = "invalid_settings"
                continue
        field = "file" if kind == "image_source" else "local_file"
        pointer = f"/sources/{index}/settings/{field}"
        value = settings.get(field)
        record.update(pointer=pointer, old=value)
        if value is None or value == "":
            record["status"] = "empty"
            continue
        if not isinstance(value, str) or "\x00" in value:
            record["status"] = "invalid_settings"
            continue
        select_path(value, record, inventory, mappings, bindings.get(pointer))
        if record["status"] in ("bound", "existing"):
            unused.discard(pointer)
        if "new" in record:
            settings[field] = record["new"]
    if unused:
        raise ValueError(f"绑定未对应到可编辑的当前属性: {sorted(unused)}")
    return entries


def write_copy(path, content):
    # Publish only a complete file. A preexisting output always wins.
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".obs-rehome-", delete=False) as fp:
        temp = Path(fp.name)
    try:
        temp.write_bytes(content)
        os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection", type=Path, help="OBS 导出的场景集合 JSON")
    parser.add_argument("--root", required=True, action="append", type=Path, help="新媒体根，可重复")
    parser.add_argument("--config", type=Path, help="目录映射和逐处绑定 JSON")
    parser.add_argument("--output", type=Path, help="新集合文件，必须尚不存在；省略时仅预览")
    args = parser.parse_args(argv)
    try:
        data, raw = read_document(args.collection)
        inventory = Inventory(args.root)
        mappings, bindings = parse_config(args.config, inventory)
        entries = migrate(data, inventory, mappings, bindings)
        counts = Counter(entry["status"] for entry in entries)
        changed = sum("new" in entry for entry in entries)
        unresolved = sum(counts[key] for key in ("ambiguous", "missing", "invalid_settings", "unsupported_path"))
        if args.output:
            if changed:
                raw = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
            write_copy(args.output, raw)
        report = dict(mode="apply" if args.output else "preview", changed=changed,
                      unresolved=unresolved, counts=counts, entries=entries)
        if any(entry.get("binding_anchor") == "pointer" for entry in entries):
            report["warnings"] = ["旧指针规则依赖数组位置；重导出或换源后请用 UUID 固化选择。"]
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 3 if unresolved else 0
    except (ValueError, OSError) as error:
        print(f"OBS 素材迁移失败: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
