"""Rebuild the Markdown and JSON catalog from tracked project roots.

Run from anywhere inside the checkout after staging project metadata.
Legacy entries use their own README and its blob identity. No existing work
is relabelled as having passed the v3 review protocol.
"""
import json
import subprocess
from pathlib import Path

ROOT = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
OUT = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args])


def summary(lines):
    for line in lines:
        value = line.strip().strip("*").strip()
        if value and not value.startswith(("#", "![", "[", "|", "<", "`", "---", ">")):
            return value
    return ""


def render():
    blobs = {}
    for record in git("ls-files", "-s", "-z").decode().split("\0"):
        if record:
            info, path = record.split("\t", 1)
            blobs[path] = info.split()[1]
    metadata = {str(Path(p).parent) for p in blobs if p.endswith("/project.json") and not p.startswith(("_", "."))}
    roots = sorted(metadata | {
        p.split("/")[0] for p in blobs if "/" in p and not p.startswith(("_", "."))
        and not any(m.startswith(p.split("/")[0] + "/") for m in metadata)
    })
    entries = []
    for name in roots:
        doc, meta = f"{name}/README.md", f"{name}/project.json"
        if meta in blobs:
            data = json.loads(git("show", f":{meta}"))
            data.update(path=name, metadata_blob=blobs[meta], source=meta)
            data.setdefault("title", data.get("name", name))
            data.setdefault("purpose", data.get("summary", data.get("core_mechanism", "")))
        elif doc in blobs:
            lines = git("show", f":{doc}").decode().splitlines()
            title = next((line.lstrip("# ").strip() for line in lines if line.startswith("# ")), name)
            data = dict(path=name, title=title, purpose=summary(lines), category="历史作品", status="历史记录", source=doc, metadata_blob=blobs[doc])
        else:
            data = dict(path=name, title=name, purpose="目录可供查看", category="历史作品", status="未分类", source=name)
        entries.append(data)
    (OUT / "index.json").write_text(json.dumps(entries, ensure_ascii=False, indent=2) + "\n")
    lines = ["# 实验室作品索引", "", "按类别浏览，或在本页检索用途、机制和项目名。历史作品链接到各自的原始说明。", ""]
    for category in sorted({e.get("category","未分类") for e in entries}):
        lines.extend([f"## {category}", ""])
        for e in entries:
            if e.get("category","未分类") != category:
                continue
            title, path = e.get("title", e["path"]), e["path"]
            desc = str(e.get("purpose","")).replace("\n"," ")
            links = []
            for key, label in (("demo","演示"),("review","评审"),("evidence","验证")):
                if isinstance(e.get(key),str) and e[key]:
                    links.append(f'[{label}](../../{path}/{e[key]})')
            lines.extend([f'- [{title}](../../{path}/) · {e.get("status","未分类")}　{desc} {" · ".join(links)}'.rstrip(), ""])
    (OUT / "README.md").write_text("\n".join(lines))
    return len(entries)


if __name__ == "__main__":
    print(f"Indexed {render()} project roots")
