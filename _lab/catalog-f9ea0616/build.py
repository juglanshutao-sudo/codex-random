"""Regenerate the searchable project catalog using the Python standard library."""
import argparse
import hashlib
import html
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit

CATALOG = Path("_lab/catalog-f9ea0616/README.md")
HISTORY = Path("_lab/history-f9ea0616/index.json")


def cell(value):
    if isinstance(value, list):
        return "、".join(cell(item) for item in value)
    if isinstance(value, dict):
        return "，".join(f"{cell(key)} = {cell(item)}" for key, item in sorted(value.items()))
    value = " ".join(str(value).split())
    for ch in "\\[]*_|`":
        value = value.replace(ch, "\\" + ch)
    return html.escape(value, quote=False)


def field(record, *keys, default="未登记"):
    return next((record[key] for key in keys if record.get(key)), default)


def read_record(file):
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ValueError(f"{file}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{file}: expected a JSON object")
    return data


def link(root, file, label):
    path = os.path.relpath(file, root / CATALOG.parent)
    return f"[{cell(label)}]({quote(path, safe='/')})"


def within(root, base, raw):
    if not isinstance(raw, str) or not raw.strip() or Path(raw).is_absolute():
        return None
    target = (base / raw).resolve()
    if target.is_relative_to(root) and target.exists():
        return target
    return None


def references(root, folder, values, label, issues, *, command=False):
    """Link paths declared relative to the project or repo. Keep run instructions as text."""
    links = []
    for entry in values if isinstance(values, list) else [values]:
        if isinstance(entry, dict):
            if not any(entry.get(key) for key in ("path", "file", "url", "command")):
                continue
            name = field(entry, "label", "title", "name", default=label)
            raw = field(entry, "path", "file", "url", "command")
        else:
            name, raw = label, entry
        if not isinstance(raw, str) or not raw.strip():
            continue
        if urlsplit(raw).scheme in ("http", "https"):
            url = quote(raw, safe=":/?#%=&+")
            links.append(f"[{cell(name)}]({url})")
            continue
        filename, mark, anchor = raw.partition("#")
        target = within(root, folder, filename) or within(root, root, filename)
        if target is not None:
            item = link(root, target, name)
            if mark:
                item = item[:-1] + "#" + quote(anchor, safe="-_") + ")"
            links.append(item)
        elif command:
            links.append(cell(raw))
        else:
            issues.append(f"{folder.relative_to(root)} / {label} 缺少目标 {raw}")
    return list(dict.fromkeys(links))


def project_entries(root, issues):
    projects = {}
    excluded = {".git", "_lab", "node_modules", ".venv", "venv", "__pycache__"}
    for directory, children, files in os.walk(root, followlinks=False):
        children[:] = sorted(d for d in children if d not in excluded and not d.startswith("."))
        if "project.json" not in files:
            continue
        folder = Path(directory)
        source = folder / "project.json"
        data = read_record(source)
        slug = folder.relative_to(root).as_posix()
        category = field(data, "category", "categories", "type")
        title = field(data, "title", "name", default=folder.name)
        ident = field(data, "project_id", "id", default=slug)
        status = field(data, "status", "delivery_status")
        version = field(data, "version", "release")
        mechanism = field(data, "core_mechanism", "mechanism")
        purpose = field(data, "purpose", "summary", "description")
        action = field(data, "main_user_action", "user_action", default="")
        tags = field(data, "keywords", "tags", default=[])
        entry = [f"### {cell(title)}", "",
                 f"{cell(ident)} · {cell(category)} · {cell(status)} · {cell(version)}", "",
                 f"用途：{cell(purpose)}  ", f"机制：{cell(mechanism)}"]
        if action:
            entry[-1] += "  "
            entry.append(f"操作：{cell(action)}")
        if tags:
            entry[-1] += "  "
            entry.append(f"关键词：{cell(tags)}")

        sources = [link(root, folder, "源码"), link(root, source, "项目记录")]
        readme = folder / "README.md"
        if readme.is_file():
            sources.append(link(root, readme, "项目说明"))
        for keys, label in [(("artifact", "artifacts"), "制品"),
                            (("demo", "screenshots", "preview"), "演示"),
                            (("review", "reviews", "review_path"), "审查"),
                            (("evidence",), "证据")]:
            refs = references(root, folder, field(data, *keys, default=[]), label, issues)
            sources.extend(refs)
            if label == "审查" and not refs:
                sources.append("审查链接未登记")
        runs = references(root, folder, field(data, "run", "run_command", default=[]),
                          "运行说明", issues, command=True)
        entry.extend(["", "运行：" + (" / ".join(runs) if runs else
                                    (link(root, readme, "见项目说明") if readme.is_file() else "未登记")),
                      "", " · ".join(sources), ""])
        projects[slug] = (cell(category), entry)
    return projects


def blob_hash(file, expected):
    content = file.read_bytes()
    payload = f"blob {len(content)}\0".encode() + content
    digest = hashlib.sha256 if len(expected) == 64 else hashlib.sha1
    return digest(payload).hexdigest()


def render(root):
    issues = []
    projects = project_entries(root, issues)
    history_path = root / HISTORY
    history = read_record(history_path)
    if not isinstance(history.get("projects"), list):
        raise ValueError(f"{history_path}: expected a projects array")
    seen = set()
    old_rows = []
    for item in sorted(history["projects"], key=lambda p: p["slug"]):
        slug = item["slug"]
        if slug in seen:
            raise ValueError(f"{history_path}: duplicate slug {slug}")
        seen.add(slug)
        if slug in projects:
            continue
        folder = within(root, root, slug)
        readme = within(root, root, item["readme"])
        if folder is None or not folder.is_dir() or readme is None or not readme.is_file():
            info = "来源缺失"
            issues.append(f"{slug} 历史来源路径缺失")
        else:
            info = link(root, readme, "项目说明") + " · " + link(root, folder, "源码")
            if blob_hash(readme, item["readme_blob"]) != item["readme_blob"]:
                issues.append(f"{slug} 的历史摘要与当前 README 版本需要重新核对")
        row = [cell(item["title"]), cell(slug), cell(item["mechanism"]), cell(item["tags"]), info]
        old_rows.append("| " + " | ".join(row) + " |")

    covered = {slug.split("/")[0] for slug in set(projects) | seen}
    for folder in sorted(root.iterdir()):
        if (folder.is_dir() and not folder.name.startswith((".", "_")) and
                (folder / "README.md").is_file() and folder.name not in covered):
            issues.append(f"{folder.name} 有项目说明，尚缺规范记录或历史摘要")

    lines = ["# 项目总目录", "",
             f"本次收录 {len(projects)} 个含规范记录的项目和 {len(old_rows)} 个历史项目。"
             "可按项目名、类别、用途、机制或关键词搜索本页。", "",
             "## 项目记录", ""]
    if not projects:
        lines += ["当前工作树尚无项目规范记录。", ""]
    for _, entry in sorted(projects.values(), key=lambda x: (x[0], x[1][0], x[1][2])):
        lines.extend(entry)
    lines += ["## 历史项目", "",
              f"历史摘要对应提交 `{cell(history['commit'])}`。各项目的运行方式见项目说明。"
              " 历史状态及评审以原项目记录为准。 " + link(root, history_path, "索引及来源版本"), "",
              "| 名称 | 目录 | 核心机制 | 标签 | 入口 |", "| --- | --- | --- | --- | --- |",
              *old_rows, ""]
    if issues:
        lines += ["## 待核对的记录", "", *(f"- {cell(i)}" for i in issues), ""]
    lines += ["从仓库根目录重新生成本页可运行 "
              "`python3 _lab/catalog-f9ea0616/build.py`，追加 `--check` 可核对内容和收录范围。", ""]
    return "\n".join(lines), issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2],
                        help="repository root (defaults to this generator's repository)")
    parser.add_argument("--check", action="store_true", help="report stale or missing records without writing")
    args = parser.parse_args()
    root = args.root.resolve()
    output = root / CATALOG
    try:
        md, issues = render(root)
        current = output.read_bytes() if output.exists() else None
        encoded = md.encode("utf-8")
        if args.check:
            for issue in issues:
                print(issue, file=sys.stderr)
            if encoded != current:
                print(f"Catalog is missing or stale: {output}", file=sys.stderr)
            return int(bool(issues) or encoded != current)
        if encoded != current:
            output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
                tmp.write(encoded)
            Path(tmp.name).replace(output)
        print(f"{output} ({len(issues)} records to check)")
        return 0
    except (KeyError, TypeError, ValueError, OSError) as exc:
        print(f"Cannot generate catalog: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
