"""Render the Markdown catalogue from a Git revision, including sparse checkouts."""
import argparse
import json
from pathlib import Path
import subprocess
from urllib.parse import quote


def git(*args):
    return subprocess.check_output(["git", *args])


def cell(value):
    return str(value).replace("\n", " ").replace("|", "\\|")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    revision = git("rev-parse", args.ref).decode().strip()
    tree = {}
    for row in git("ls-tree", "-rz", revision).split(b"\0"):
        if row:
            header, name = row.split(b"\t", 1)
            tree[name.decode()] = header.split()[-1].decode()
    catalog = Path(__file__).with_name("history-at-36bfbe0.json")
    legacy = {entry["path"]: entry for entry in json.loads(catalog.read_text())}
    projects = {}
    for name, blob in tree.items():
        if not name.endswith("/project.json") or name.startswith(("_lab/", "registry/")):
            continue
        data = json.loads(git("cat-file", "blob", blob))
        folder = name.rsplit("/", 1)[0]
        projects[folder] = (data, blob)
    for directory, entry in legacy.items():
        source = entry["source"]
        if directory in projects or source not in tree:
            continue
        current = tree[source]
        if current == entry["source_blob"]:
            data = {"name": entry["title"], "purpose": entry["use"], "category":"历史作品"}
        else:
            header = git("cat-file", "blob", current).decode().splitlines()[0]
            data = {"name":header.strip("# "), "purpose":"README 已更新，详见项目说明", "category":"历史作品"}
        data["status"] = "历史收录"
        projects[directory] = (data, current)
    # Capture new top-level legacy folders whose authors have supplied only a README.
    for name, blob in tree.items():
        if name.count("/") != 1 or not name.endswith("/README.md") or name.startswith(("_", ".")):
            continue
        folder = name.rsplit("/", 1)[0]
        if folder not in projects and not any(d.startswith(folder+"/") for d in projects):
            projects[folder] = ({"category":"其他作品","name":folder,"status":"见说明"}, blob)
    rows = ["# 作品索引", "", "按类别浏览，或在本页查找用途与机制。点击作品名进入源码、运行说明与证据。", "",
            "| 类别 | 作品 | 用途或机制 | 项目记录状态 | 来源版本 |",
            "| --- | --- | --- | --- | --- |"]
    ordered = sorted(projects.items(), key=lambda item: (str(item[1][0].get("category","")), item[0]))
    for directory, (data, blob) in ordered:
        name = data.get("title") or data.get("name") or directory
        use = data.get("purpose") or data.get("core_mechanism") or data.get("mechanism") or data.get("summary") or "见项目说明"
        category = data.get("category") or data.get("type") or "其他作品"
        status = data.get("status") or "见项目说明"
        link = "../../" + quote(directory, safe="/-") + "/"
        rows.append(f"| {cell(category)} | [{cell(name)}]({link}) | {cell(use)} | {cell(status)} | `{blob[:10]}` |")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(rows) + "\n")
    print(f"{len(projects)} entries at {revision}")


if __name__ == "__main__":
    main()
