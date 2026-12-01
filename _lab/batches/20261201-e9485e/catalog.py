"""Build a directory of all saved projects, using the staged index as the source.

Run from the repository root after staging project files. Each row keeps the
content identifier of its metadata or legacy README so stale rows are visible.
"""
import json
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


def collect():
    entries = {}
    for record in git("ls-files", "-s", "-z").decode().split("\0"):
        if not record:
            continue
        identity, path = record.split("\t", 1)
        parts = Path(path).parts
        if len(parts) < 2 or parts[0].startswith((".", "_")):
            continue
        name = parts[-1].lower()
        project_root = len(parts) == 2 or (len(parts) == 3 and parts[0] == "projects")
        if project_root and name in ("project.json", "readme.md"):
            directory = "/".join(parts[:-1])
            entries.setdefault(directory, {})[name] = (path, identity.split()[1])
    rows = []
    for directory, files in sorted(entries.items()):
        entry, sha = files.get("project.json", files.get("readme.md"))
        content = git("cat-file", "-p", sha).decode("utf-8-sig")
        data = json.loads(content) if entry.endswith(".json") else {}
        title = next((s[2:].strip() for s in content.splitlines() if s.startswith("# ")), directory)
        data = data if isinstance(data, dict) else {}
        def label(*keys, default=""):
            return next((data[k] for k in keys if isinstance(data.get(k), str) and data[k]), default)
        prose = next((s.strip() for s in content.splitlines() if s.strip() and s.strip()[0] not in '#!<[`|-{'), "")
        rows.append(dict(path=directory, source=entry, blob=sha, name=label("name","title", default=title),
                         category=label("category","type",default="历史项目"), status=label("status",default="见原项目"),
                         purpose=label("purpose","summary",default=prose[:200]), mechanism=label("mechanism","core_mechanism")))
    return rows


def main():
    rows = collect()
    output = Path("_lab/catalog")
    output.mkdir(parents=True, exist_ok=True)
    (output/"directory.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False)+"\n")
    def cell(value):
        return re.sub(r"\s+", " ", value).replace("|","\\|").replace("[",r"\[").replace("]",r"\]")
    groups = sorted({r["category"] for r in rows})
    lines = ["# 作品目录", "", "按类别浏览，源目录提供运行方法、示例和作者的验证记录。历史作品沿用原说明中的状态。", ""]
    for k in groups:
        lines.extend(["## "+cell(k), "", "| 作品 | 用途或机制 | 状态 |", "| --- | --- | --- |"])
        for r in rows:
            if r["category"] == k:
                lines.append(f'| [{cell(r["name"])}](../../{r["path"]}/) | {cell(r["mechanism"] or r["purpose"])} | {cell(r["status"])} |')
        lines.append("")
    (output/"directory.md").write_text("\n".join(lines).rstrip()+"\n")


if __name__ == "__main__":
    main()
