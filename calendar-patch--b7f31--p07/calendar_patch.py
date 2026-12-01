#!/usr/bin/env python3
"""Inspect differences between two local podcast RSS 2.0 snapshots."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

from identity import Episode, compare

LIMIT = 32 * 1024 * 1024
ACTIONS = {
    "review": "逐条核对身份冲突或缺失的字段。",
    "guid-changed": "核对旧 GUID；确认是否应在新托管平台恢复它。",
    "media-url-changed": "检查新音频地址能否播放正确的节目。",
    "metadata-changed": "确认标题或发布日期的编辑意图。",
    "old-only": "在新源清点此集；留意历史条数上限和双键同时变化。",
    "new-only": "确认这是新发布的单集，或检查双键是否同时变化。",
    "unchanged": "所比较的字段一致。",
}
ATTENTION = {"review", "guid-changed", "old-only"}


class NoDoctype(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("DTD declarations are unsupported")


def http_url(value):
    try:
        parsed = urlsplit(value)
        return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                and not any(c.isspace() for c in value))
    except ValueError:
        return False


def episode(node):
    issues = []
    guids = []
    urls = []
    for key, target in (("guid", guids), ("enclosure", urls)):
        parts = node.findall(key)
        if len(parts) > 1:
            issues.append("multiple-" + key)
        for part in parts:
            value = (part.text or "") if key == "guid" else part.get("url", "")
            if not value.strip() or len(part) or (key == "enclosure" and not http_url(value)):
                issues.append("invalid-" + key)
            else:
                target.append(value)
    return Episode(node.findtext("title", ""), tuple(guids), tuple(urls),
                   node.findtext("pubDate", ""), tuple(sorted(set(issues))))


def snapshot(path):
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError(f"{path}: snapshot exceeds 32 MiB")
    try:
        root = ET.fromstring(data, parser=ET.XMLParser(target=NoDoctype()))
        channels = root.findall("channel")
        if root.tag != "rss" or root.get("version") != "2.0" or len(channels) != 1:
            raise ValueError("expected RSS 2.0 with exactly one unqualified channel")
        channel = channels[0]
        items = [episode(node) for node in channel.findall("item")]
    except (ET.ParseError, ValueError, LookupError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    return items, {"channel": channel.findtext("title", ""), "items": len(items),
                   "sha256": sha256(data).hexdigest()}


def audit(before, after):
    old, old_info = snapshot(before)
    new, new_info = snapshot(after)
    result = compare(old, new)
    counts = Counter(g["status"] for g in result["groups"])
    return {"schema": 1, "old": old_info, "new": new_info, "counts": dict(counts),
            "attention": sum(counts[k] for k in ATTENTION), **result}


def printable(value):
    return str(value).encode("unicode_escape").decode() if not str(value).isprintable() else str(value)


def display(report):
    print(f"播客迁移清单  |  {report['old']['items']} → {report['new']['items']} 集")
    print("快照", printable(report["old"]["channel"]), "→", printable(report["new"]["channel"]))
    print("分组", "  ".join(f"{k} {v}" for k, v in report["counts"].items()) or "0")
    print(f"优先核对 {report['attention']} 组")
    for row in sorted(report["groups"], key=lambda group: list(ACTIONS).index(group["status"])):
        if row["status"] == "unchanged":
            continue
        print(f"\n[{row['status']}] {ACTIONS[row['status']]}")
        for ref in row["items"]:
            item = report["episodes"][ref]
            print(f"  {ref}  {printable(item['title']) or '（无标题）'}")
            print("    GUID", printable(" | ".join(item["guids"])) or "∅")
            print("    URL ", printable(" | ".join(item["enclosures"])) or "∅")
        if row["changes"]:
            for key, values in row["changes"].items():
                if key in ("title", "published"):
                    print(f"    {key}: {printable(values[0])} → {printable(values[1])}")
        for reason in row["reasons"]:
            print("    !", reason)
        for proof in row["evidence"]:
            print("    =", proof["kind"], printable(proof["value"]), "↔", ", ".join(proof["items"]))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="旧 RSS 文件")
    parser.add_argument("after", type=Path, help="新 RSS 文件")
    parser.add_argument("--json", action="store_true", help="完整 JSON 清单")
    parser.add_argument("--check", action="store_true", help="优先核对组存在时返回 1")
    args = parser.parse_args(argv)
    try:
        report = audit(args.before, args.after)
    except (OSError, ValueError) as exc:
        print(f"calendar-patch: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        display(report)
    return int(args.check and report["attention"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
