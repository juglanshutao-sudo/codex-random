"""Build the repository reading index from a Git tree, including sparse checkouts."""
from pathlib import Path, PurePosixPath
from collections import defaultdict
import argparse
import json
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args])


def read_tree(rev):
    paths = {}
    for record in git("ls-tree", "-rz", rev).split(b"\0"):
        if record:
            attributes, path = record.split(b"\t", 1)
            paths[path.decode()] = attributes.split()[2].decode()
    return paths


def gather(rev):
    paths = read_tree(rev)
    roots = {str(PurePosixPath(p).parent) for p in paths if p.endswith("/project.json")
             and not p.startswith(("_", "."))}
    for p in paths:
        pieces = p.split("/")
        if len(pieces) == 2 and pieces[1].lower() == "readme.md" and not p.startswith(("_", ".")):
            roots.add(pieces[0])
    records = []
    for root in sorted(roots):
        metadata = root + "/project.json"
        readme = root + "/README.md"
        if metadata in paths:
            data = json.loads(git("cat-file", "blob", paths[metadata]))
            if not isinstance(data, dict):
                data = {}
            title = data.get("title") or data.get("name") or root
            category = data.get("category") or "项目元数据"
            summary = data.get("summary") or data.get("core_mechanism") or data.get("description") or ""
            state = data.get("status") or "见项目记录"
            source = metadata
        else:
            lines = git("cat-file", "blob", paths[readme]).decode("utf-8-sig").splitlines()
            title = next((x[2:].strip() for x in lines if x.startswith("# ")), root)
            summary = next((x.strip() for x in lines if x.strip() and not x.lstrip().startswith(("#", "!", "[", "|", "`", "<", "**["))), "")
            category, state, source = "历史作品", "见原项目说明", readme
        records.append(dict(path=root, title=title, category=category, summary=summary,
                            status=state, source=source, source_blob=paths[source]))
    return records


def cell(value):
    return re.sub(r"\s+", " ", str(value)).replace("|", "\\|")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", nargs="?", default="HEAD")
    args = parser.parse_args()
    records = gather(args.revision)
    here = Path(__file__).resolve().parent
    (here / "index.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    groups = defaultdict(list)
    for record in records:
        groups[str(record["category"])].append(record)
    lines = ["# 作品目录", "", "按类别浏览，或搜索用途和机制。每条机器索引都记录来源文件及其 Git 内容版本。", ""]
    for category, entries in sorted(groups.items()):
        lines.extend([f"## {category}", "", "| 项目 | 用途或机制 | 状态 |", "|---|---|---|"])
        for entry in entries:
            lines.append(f"| [{cell(entry['title'])}](../../{entry['path']}/) | {cell(entry['summary'])} | {cell(entry['status'])} |")
        lines.append("")
    (here / "README.md").write_text("\n".join(lines))
    print(f"Indexed {len(records)} projects in {len(groups)} groups")


if __name__ == "__main__":
    main()
