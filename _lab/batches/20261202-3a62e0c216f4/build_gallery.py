"""Generate the Markdown and offline HTML exhibitions from canonical project records."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = {
    "A": "视觉与声音作品", "B": "游戏", "C": "实用软件", "D": "创作工具",
    "E": "AI 工作流", "F": "工程与科研", "G": "基础系统",
}


def projects():
    seen = set()
    rows = []
    for directory in sorted(ROOT.glob("*--3a62--p??")):
        row = json.loads((directory / "project.json").read_text(encoding="utf-8"))
        slot = row["slot"]
        if row["batch_id"] != HERE.name or slot in seen or row["category"] not in CATEGORIES:
            raise ValueError(f"Inconsistent identity in {directory}")
        seen.add(slot)
        rows.append((slot, directory, row))
    expected = {f"P{n:02d}" for n in range(1, 17)}
    if seen != expected:
        raise ValueError(f"Unexpected slot set {sorted(seen ^ expected)}")
    return sorted(rows)


def links(directory, row, draft):
    fields = [
        ("README.md", "源码与运行"),
        (row.get("exhibit") or row.get("demo"), row.get("exhibit_label", "示例")),
        (row.get("review"), "独立评审"),
    ]
    for field, label in fields:
        if not isinstance(field, str) or not field:
            if draft:
                continue
            raise ValueError(f"Missing {label} for {directory.name}")
        target = (directory / field).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            if draft:
                continue
            raise ValueError(f"Broken link in {directory.name}: {field}")
        yield label, "../../../" + quote(directory.name) + "/" + quote(field)


def render(draft):
    markdown = ["# 本批作品与复现入口", "",
                "[打开可筛选的作品目录](index.html) · [批次报告](report.md)", ""]
    groups = defaultdict(list)
    html = []
    for slot, directory, row in projects():
        category = row["category"]
        source = list(links(directory, row, draft))
        title, mechanism, status = (row[key] for key in ("title", "core_mechanism", "status"))
        groups[category].extend([f"### {slot}　{title}", "", mechanism, "",
            status + " · " + " · ".join(f"[{label}]({url})" for label, url in source), ""])
        actions = " ".join(f'<a href="{escape(url)}">{escape(label)}</a>' for label, url in source)
        html.append(
            f'<article class="entry" data-category="{category}">'
            f'<span class="group">{slot} · {CATEGORIES[category]}</span>'
            f'<div><h3>{escape(title)}</h3><p>{escape(mechanism)}</p><small>{escape(status)}</small></div>'
            f'<div class="links">{actions}</div></article>'
        )
    for category, label in CATEGORIES.items():
        if category in groups:
            markdown.extend([f"## {label}", "", *groups[category]])
    options = "".join(f'<option value="{code}">{label}</option>' for code, label in CATEGORIES.items() if code in groups)
    template = (HERE / "exhibition.template.html").read_text(encoding="utf-8")
    return {
        "gallery.md": "\n".join(markdown).rstrip() + "\n",
        "index.html": template.replace("@@ROWS@@", "\n".join(html)).replace("@@OPTIONS@@", options),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--draft", action="store_true", help="allow missing work-in-progress links")
    args = parser.parse_args()
    for name, content in render(args.draft).items():
        path = HERE / name
        if args.check:
            if path.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Regenerate {name}")
        else:
            path.write_text(content, encoding="utf-8")
