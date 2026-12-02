"""Generate the batch gallery from project manifests. Run with --check in CI."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
COUNT = 16
CATEGORIES = dict(A="视觉与交互作品", B="完整游戏", C="实用独立软件", D="创作工具",
                  E="AI 工作流", F="工程与科研", G="基础系统")


def load_records():
    suffix = BATCH.split("-")[-1]
    name = f"*--{suffix}--p[0-9][0-9]/project.json"
    paths = {path for pattern in [name, "projects/" + name] for path in ROOT.glob(pattern)}
    if (ROOT / ".git").exists():
        tracked = subprocess.check_output(
            ["git", "-C", ROOT, "ls-files", "-z", "--", name, "projects/" + name]
        ).decode().split("\0")
        unavailable = [item for item in tracked if item and not (ROOT / item).is_file()]
        if unavailable:
            raise SystemExit("Missing tracked project manifests: " + ", ".join(sorted(unavailable)))
    rows = {}
    valid_slots = {f"P{i:02}" for i in range(1, COUNT + 1)}
    for source in sorted(paths):
        raw = source.read_bytes()
        data = json.loads(raw)
        slot = data["slot"]
        if data["batch_id"] != BATCH or slot not in valid_slots:
            raise ValueError(f"{source}: inconsistent batch or slot")
        if not source.parent.name.endswith("--" + slot.lower()) or slot in rows:
            raise ValueError(f"{source}: duplicate or mismatched slot {slot}")
        directory = source.parent.relative_to(ROOT).as_posix()
        if data.get("project_path", directory).rstrip("/") != directory:
            raise ValueError(f"{source}: project_path differs from actual directory")
        rows[slot] = dict(slot=slot, title=data.get("title") or data.get("name") or directory,
                          category=data["category"], status=data["status"], version=data.get("version"),
                          purpose=data.get("purpose", ""), mechanism=data.get("core_mechanism", ""),
                          run=data.get("run"), demo=data.get("demo"), evidence=data.get("evidence"),
                          review=data.get("review"), keywords=data.get("keywords", []),
                          project=directory, source=source.relative_to(ROOT).as_posix(),
                          source_sha256=hashlib.sha256(raw).hexdigest())
    return [rows[slot] for slot in sorted(rows)]


def inline(value):
    return " ".join(str(value).split())


def resources(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from resources(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from resources(item)


def run_commands(value):
    if isinstance(value, dict):
        for key in ("command", "commands", "example"):
            if key in value:
                yield from resources(value[key])
    else:
        yield from resources(value)


def resource_link(value, directory):
    if urlsplit(value).scheme in {"https", "http"}:
        return f"<{value}>" if not re.search(r"[\s<>]", value) else ""
    if len(value) > 512 or value.startswith(("/", "~")) or "\n" in value:
        return ""
    raw_path, sep, fragment = value.partition("#")
    path = (ROOT / directory / raw_path).resolve()
    if not raw_path or not path.is_relative_to(ROOT / directory) or not path.is_file():
        return ""
    url = quote(os.path.relpath(path, HERE)) + (sep + quote(fragment) if sep else "")
    return f"[{path.name}]({url})"


def render(rows):
    statuses = Counter(row["status"] for row in rows)
    lines = [f"# 批次作品索引 · {BATCH}", "",
             f"已收录 {len(rows)}/{COUNT} 个项目目录。每项状态取自对应版本的项目元数据。", ""]
    if statuses:
        lines.extend([" · ".join(f"{status} {count}" for status, count in sorted(statuses.items())), ""])
    lines.extend(["[机器可读索引](gallery.json)", ""])
    for key in sorted({row["category"] for row in rows}):
        lines.extend([f"## {CATEGORIES.get(key, key)}", ""])
        for row in (item for item in rows if item["category"] == key):
            relative = quote(os.path.relpath(ROOT / row["project"], HERE)) + "/"
            lines.extend([f"### {row['slot']} · [{row['title']}]({relative})", "",
                          f"{row['status']}" + (f" · {row['version']}" if row["version"] else ""), ""])
            for field in ["purpose", "mechanism"]:
                if row[field]:
                    lines.extend([inline(row[field]), ""])
            for command in dict.fromkeys(run_commands(row["run"])):
                fence = "`" * max(3, 1 + max((len(m) for m in re.findall(r"`+", command)), default=0))
                lines.extend([fence, command.strip(), fence, ""])
            for field, label in [("demo", "体验"), ("evidence", "证据"), ("review", "审查")]:
                links = [resource_link(value, row["project"]) for value in resources(row[field])]
                if any(links):
                    lines.extend([label + " · " + " · ".join(dict.fromkeys(filter(None, links))), ""])
            lines.extend([f"[源码]({relative}) · [项目元数据]({relative}project.json)", ""])
    index = dict(batch_id=BATCH, expected_slots=COUNT, received_manifests=len(rows), projects=rows)
    return {"gallery.md": "\n".join(lines).rstrip() + "\n",
            "gallery.json": json.dumps(index, ensure_ascii=False, indent=2) + "\n"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, output in render(load_records()).items():
        path = HERE / name
        raw = output.encode("utf-8")
        if args.check:
            if not path.is_file() or path.read_bytes() != raw:
                raise SystemExit(f"Stale batch gallery: {name}")
        else:
            path.write_bytes(raw)


if __name__ == "__main__":
    main()
