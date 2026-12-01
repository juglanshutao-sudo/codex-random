"""Build the lab's reading-room index from Git-tracked project records and legacy READMEs."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import quote


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CATEGORIES = {
    "A": "视觉与交互作品", "B": "完整游戏", "C": "实用软件", "D": "创作工具",
    "E": "AI 工作流", "F": "工程与科研", "G": "基础系统", "legacy": "历史作品",
    "other": "其他已登记作品",
}


def tracked_files():
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return {PurePosixPath(name.decode()) for name in raw.split(b"\0") if name}


def legacy_description(body):
    paragraphs = re.split(r"\n\s*\n", body)
    for paragraph in paragraphs:
        text = paragraph.strip()
        if not text or text.startswith(("#", "!", "[", "<", "|", "```", "- ", "* ")):
            continue
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"\s+", " ", text.replace("**", "")).strip()
        if text:
            return text if len(text) < 161 else text[:157] + "…"
    return ""


def collect(files):
    records = []
    historical = json.loads((HERE / "legacy_categories.json").read_text())
    dirs = set()
    readmes = {}
    for path in files:
        if path.name.lower() not in {"readme.md", "project.json"} or path.parts[0].startswith((".", "_")):
            continue
        at_root = len(path.parts) == 2 and path.parent.name != "projects"
        in_projects = len(path.parts) == 3 and path.parts[0] == "projects"
        if at_root or in_projects:
            dirs.add(path.parent)
            if path.name.lower() == "readme.md":
                readmes[path.parent] = path
    for folder in sorted(dirs):
        meta = folder / "project.json"
        readme = readmes.get(folder)
        source = meta if meta in files else readme
        if not source:
            continue
        raw = (ROOT / source).read_bytes()
        body = (ROOT / readme).read_text() if readme else ""
        title = next((line[2:].strip() for line in body.splitlines() if line.startswith("# ")), folder.name)
        structured = source == meta
        info = json.loads(raw) if structured else {}
        category = info.get("category")
        if not isinstance(category, str) or category not in CATEGORIES:
            category = "other" if structured else "legacy"
        prior = historical.get(str(folder), {})
        if not structured and prior.get("readme_sha256") == hashlib.sha256(raw).hexdigest():
            category = prior["category"]
        links = {}
        for key in ("demo", "review", "evidence"):
            val = info.get(key)
            if isinstance(val, str) and folder / val in files:
                links[key] = str(folder / val)
        record = {
            "path": str(folder),
            "title": str(info.get("name") or info.get("title") or title),
            "category": category,
            "description": info.get("summary") if isinstance(info.get("summary"), str) else legacy_description(body),
            "status": info.get("status", "见项目说明" if structured else "历史收录，未在本批复验"),
            "source": str(source),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "readme": str(readme or source),
            "links": links,
        }
        if structured and readme:
            record["readme_sha256"] = hashlib.sha256((ROOT / readme).read_bytes()).hexdigest()
        if structured:
            record["project_id"] = info.get("project_id")
        records.append(record)
    return records


def link(label, path):
    label = str(label).replace("[", "［").replace("]", "］")
    return f"[{label}](../../{quote(path, safe='/.-_')})"


def render(records):
    lines = ["# 实验室作品目录", "", "点击项目名查看运行或复现步骤。可按分类浏览，也可在本页搜索用途和机制。[机器索引](works.json)", ""]
    for category, name in CATEGORIES.items():
        group = [r for r in records if r["category"] == category]
        if not group:
            continue
        lines.extend([f"## {name}（{len(group)}）", ""])
        for r in group:
            parts = [link(r["title"], r["readme"]), f'（{r["status"]}）', r["description"]]
            for key, label in (("demo", "体验"), ("review", "评审"), ("evidence", "验证")):
                if key in r["links"]:
                    parts.append(link(label, r["links"][key]))
            lines.extend(["- " + " ".join(str(p) for p in parts if p), ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report outdated generated files without writing")
    args = parser.parse_args()
    records = collect(tracked_files())
    files = {
        HERE / "works.json": json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        HERE / "works.md": render(records),
    }
    stale = []
    for dest, data in files.items():
        if args.check:
            if not dest.exists() or dest.read_text() != data:
                stale.append(dest.name)
        else:
            dest.write_text(data)
    if stale:
        parser.exit(1, "Stale catalog files: " + ", ".join(stale) + "\n")
    print(f"{len(records)} project directories indexed")


if __name__ == "__main__":
    main()
