"""Render this batch's GitHub-native gallery from the canonical project records."""
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
CATEGORIES = {
    "A": "艺术与交互", "B": "完整游戏", "C": "实用软件", "D": "创作工具",
    "E": "AI 工作流", "F": "工程与科研", "G": "基础系统",
}
STATES = {
    "registered": "已登记", "in_development": "开发中", "in_review": "独立评审中",
    "reviewed": "已通过独立复验", "completed": "已交付", "blocked": "受阻",
}


def link(name, target):
    return f"[{name}](../../../{target})"


def render():
    projects = [json.loads(p.read_text()) for p in sorted(ROOT.glob("*--8fd9--p*/project.json"))]
    projects.sort(key=lambda p: p["slot"])
    slots = [p["slot"] for p in projects]
    if slots != [f"P{i:02}" for i in range(1, 17)]:
        raise ValueError(f"Missing or duplicate slots in {slots}")
    lines = ["# 项目目录 · 20261202-8fd9f3ac07", "", "按类别浏览。每项的运行命令、样例和适用边界见项目说明。", ""]
    for code, category in CATEGORIES.items():
        group = [p for p in projects if p["category"] == code]
        if not group:
            continue
        lines += [f"## {category}", ""]
        for p in group:
            path = p["project_path"]
            if path != Path(path).name or not (ROOT / path / "project.json").is_file():
                raise ValueError(f"Project path does not match a local record: {path}")
            lines += [f"### {p['slot']} · {p['title']}", "",
                      f"{p['purpose']}。{p['core_mechanism']}。", "",
                      f"**{STATES[p['status']]}**　{link('项目与运行说明', path + '/')}"]
            if p.get("demo"):
                lines[-1] += " · " + link("演示", path + "/" + p["demo"])
            if p.get("preview"):
                lines[-1] += " · " + link("实图", path + "/" + p["preview"])
            if p.get("comparison_document"):
                lines[-1] += " · " + link("参照与依据", path + "/" + p["comparison_document"])
            if p.get("review"):
                lines[-1] += " · " + link("评审记录", path + "/" + p["review"])
            if p.get("run"):
                lines.extend(["", f"在项目目录运行 `{p['run']}`。"])
            if p.get("reviews") and len(p["reviews"]) > 1:
                lines.extend(["", " · ".join(link(Path(report).stem, report) for report in p["reviews"])])
            lines.append("")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (BATCH / "gallery.md").write_text(render())
