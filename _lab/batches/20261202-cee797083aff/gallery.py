"""Generate this batch's Markdown gallery from the sixteen project records."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GROUPS = {
    "研究实验": ["F"],
    "资料处理": ["C"],
    "系统语义": ["G"],
    "创作与游戏": ["A", "B", "D"],
}


def link(label, path):
    return f"[{label}]({quote(os.path.relpath(path, HERE))})"


def render():
    selections = json.loads((HERE / "selection.json").read_text())
    projects = []
    for choice in selections:
        if "slot" in choice:
            directory = ROOT / choice["project_path"]
            record = json.loads((directory / "project.json").read_text())
            projects.append((choice, directory, record))
    assert len({r["project_id"] for _, _, r in projects}) == 16
    lines = ["# 作品与实验", "", "批次 20261202-cee797083aff 的运行命令均从对应项目目录执行。", ""]
    for name, categories in GROUPS.items():
        lines.extend([f"## {name}", ""])
        for choice, directory, record in projects:
            if record["category"] not in categories:
                continue
            lines.extend([f'### {choice["slot"]}　{record["title"]}', "",
                          record["core_mechanism"], "", f'状态为{record["status"]}。', ""])
            preview = record.get("preview")
            if isinstance(preview, str) and (directory / preview).is_file():
                lines.extend(["!" + link(record["title"], directory / preview), ""])
            if record.get("run"):
                lines.extend(["```text", record["run"], "```", ""])
            entries = [link("源码与说明", directory)]
            for key, label in [("demo", "演示或结果"), ("review", "独立审查")]:
                if isinstance(record.get(key), str) and (directory / record[key]).exists():
                    entries.append(link(label, directory / record[key]))
            lines.extend([" · ".join(entries), ""])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output = HERE / "gallery.md"
    content = render()
    if parser.parse_args().check:
        if not output.is_file() or output.read_text() != content:
            raise SystemExit("gallery.md requires regeneration")
    else:
        output.write_text(content)
