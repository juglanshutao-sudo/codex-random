"""Build a batch gallery from its 16 canonical project records."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = {
    "A": "视觉与声音作品", "B": "游戏", "C": "实用软件", "D": "创作工具",
    "E": "AI 工作流", "F": "工程与科研", "G": "基础系统",
}


def project_link(directory, relative):
    return "../../../" + quote(directory.name) + "/" + quote(relative)


def build():
    groups = defaultdict(list)
    seen = set()
    for directory in sorted(ROOT.glob("*--3a62--p??")):
        row = json.loads((directory / "project.json").read_text(encoding="utf-8"))
        slot = row["slot"]
        if row["batch_id"] != HERE.name or slot in seen:
            raise ValueError(f"Inconsistent identity in {directory}")
        seen.add(slot)
        groups[row["category"]].append((slot, directory, row))
    expected = {f"P{n:02d}" for n in range(1, 17)}
    if seen != expected:
        raise ValueError(f"Unexpected slot set {sorted(seen ^ expected)}")
    lines = ["# 本批作品与复现入口", "", "从以下类别选择项目。每项的源码入口附有运行命令、输入格式和适用范围。研究结果的适用条件见原始实验记录。", ""]
    for category, heading in CATEGORIES.items():
        if category not in groups:
            continue
        lines.extend([f"## {heading}", ""])
        for slot, directory, row in sorted(groups[category]):
            lines.extend([f"### {slot}　{row['title']}", "", row["core_mechanism"], ""])
            links = []
            for field, label in [("README.md", "源码与运行"), (row.get("demo"), "体验或样例"), (row.get("review"), "独立评审")]:
                if not isinstance(field, str) or not field:
                    continue
                target = (directory / field).resolve()
                if not target.is_relative_to(ROOT) or not target.exists():
                    raise ValueError(f"Broken project link in {slot}: {field}")
                links.append(f"[{label}]({project_link(directory, field)})")
            lines.extend([f"{row['status']} · " + " · ".join(links), ""])
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    output = HERE / "gallery.md"
    content = build()
    if args.check:
        if output.read_text(encoding="utf-8") != content:
            raise SystemExit("Regenerate gallery.md")
    else:
        output.write_text(content, encoding="utf-8")
