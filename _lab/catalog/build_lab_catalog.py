"""Render a Markdown catalogue from the committed work, including legacy README-only projects."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8")

def cell(text):
    return " ".join(str(text).replace("|", "／").split())

def build(ref):
    entries = {}
    for row in git("ls-tree", "-rz", ref).rstrip("\0").split("\0"):
        meta, path = row.split("\t", 1)
        entries[path] = meta.split()[-1]
    trees = dict(line.split("\t")[::-1] for line in git("ls-tree", "-d", ref).splitlines())
    projects = sorted({path.split("/")[0] for path in entries
                       if re.fullmatch(r"[^_.][^/]*/(?:README\.md|project\.json)", path, re.I)})
    lines = ["# 项目目录", "", "索引从 Git 中已保存的项目说明和元数据生成。历史作品沿用其原说明。", ""]
    records = []
    for directory in projects:
        readme = next((p for p in entries if p.lower() == (directory + "/readme.md").lower()), None)
        manifest = directory + "/project.json"
        data = {}
        if manifest in entries:
            data = json.loads(git("cat-file", "blob", entries[manifest]))
            if not isinstance(data, dict):
                raise ValueError(manifest)
        source = manifest if data else readme
        if not source:
            continue
        doc = git("cat-file", "blob", entries[readme]) if readme else ""
        name = re.search(r"^# +(.+?)\s*$", doc, re.M)
        title = data.get("title") or data.get("name") or (name.group(1) if name else directory)
        category = data.get("category", "历史作品")
        status = data.get("status", "见原项目说明")
        link = "../../" + quote(directory) + "/"
        mechanism = data.get("core_mechanism") or data.get("mechanism") or ""
        metadata_link = f"[记录]({link}project.json)" if data else f"[使用说明]({link}README.md)"
        tree_id = trees[directory].split()[-1]
        records.append((cell(category), cell(title), cell(status), link, tree_id[:12], cell(mechanism), metadata_link))
    for category in sorted({r[0] for r in records}):
        lines.extend(["## " + category, "", "|项目与体验入口|核心机制|项目记录状态|版本与说明|", "|---|---|---|---|"])
        for c, title, status, link, sha, mechanism, metadata_link in records:
            if c == category:
                lines.append(f"|[{title}]({link})|{mechanism}|{status}|{metadata_link} · `{sha}`|")
        lines.append("")
    return "\n".join(lines)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("projects.md"))
    args = parser.parse_args()
    args.output.write_text(build(args.ref), encoding="utf-8")
