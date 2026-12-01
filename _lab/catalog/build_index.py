"""Regenerate the repository's directory and mechanism index from tracked inputs."""
import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
GROUPS = {"A": "视觉与交互作品", "B": "游戏", "C": "实用软件", "D": "创作工具",
          "E": "AI 工作流", "F": "工程与科研", "G": "基础系统"}


def tracked_paths():
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return {Path(s.decode("utf-8")) for s in raw.split(b"\0") if s}


def records():
    paths = tracked_paths()
    metadata = {p.parent: p for p in paths if p.name == "project.json"
                and p.parts[0] not in {"_lab", ".github", "registry"}}
    legacy = {p.parent: p for p in paths if p.name.lower() == "readme.md"
              and p.parts[0] not in {"_lab", ".github", "registry", "docs"}
              and (len(p.parts) == 2 or (len(p.parts) == 3 and p.parts[0] == "projects"))}
    # Collections can have a README of their own. Show their individual projects.
    directories = set(metadata) | set(legacy)
    directories = {d for d in directories if not any(x != d and d in x.parents for x in directories)}
    for d in sorted(directories):
        source = metadata.get(d) or legacy[d]
        raw = (ROOT / source).read_bytes()
        props = json.loads(raw) if d in metadata else {}
        readme = legacy.get(d, d / "README.md")
        lines = (ROOT / readme).read_text(errors="replace").splitlines() if readme in paths else []
        title = next((l[2:].strip() for l in lines if l.startswith("# ")), d.name)
        paragraphs = [line.strip() for line in lines if line.strip() and line.strip()[0].isalnum()]
        legacy_summary = next(iter(paragraphs), "")
        legacy_summary = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", legacy_summary).replace("**", "")
        if len(legacy_summary) > 140:
            boundary = max(legacy_summary.rfind(mark, 0, 140) for mark in "。？！")
            legacy_summary = legacy_summary[:boundary + 1] if boundary >= 45 else legacy_summary[:138] + "…"

        def field(*names, default=""):
            return next((props[n] for n in names if isinstance(props.get(n), str) and props[n]), default)
        yield {"path": d.as_posix(), "name": field("name", "title", default=title),
               "category": field("category", "type"), "status": field("status", default="历史收录"),
               "mechanism": field("core_mechanism", "mechanism", "summary", "description", default=legacy_summary),
               "source": source.as_posix(), "source_sha256": hashlib.sha256(raw).hexdigest(),
               "review": field("review"), "demo": field("demo")}


def cell(s):
    return " ".join(s.splitlines()).replace("|", "&#124;")


def hyperlink(label, path):
    return f"[{cell(label)}](../../{quote(path, safe='/')})"


def build():
    rows = list(records())
    groups = defaultdict(list)
    for r in rows:
        groups[GROUPS.get(r["category"], r["category"] or "历史作品与未分类记录")].append(r)
    lines = ["# 实验室项目目录", "", f"共收录 {len(rows)} 个有来源记录的项目目录。可按类别浏览或搜索机制、用途及项目名。作品说明中有运行步骤。", "",
             "项目元数据或历史 README 的版本摘要见 [机器索引](index.json)。", ""]
    for name, entries in sorted(groups.items()):
        lines += [f"## {name}", "", "| 作品 | 核心机制 | 项目记录状态 | 证据 |",
                  "|---|---|---|---|"]
        for r in entries:
            links = [hyperlink(label, r["path"] + "/" + r[key])
                     for key, label in [("demo", "演示"), ("review", "审查")] if r[key]]
            lines.append(f'| {hyperlink(r["name"], r["path"] + "/")} | {cell(r["mechanism"])} | {cell(r["status"])} | {" · ".join(links)} |')
        lines.append("")
    return {"index.json": json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
            "index.md": "\n".join(lines)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report stale or missing indexes")
    args = parser.parse_args()
    for filename, contents in build().items():
        path = OUT / filename
        if args.check:
            if not path.exists() or path.read_text() != contents:
                parser.exit(1, f"stale index: {filename}\n")
        else:
            path.write_text(contents)
