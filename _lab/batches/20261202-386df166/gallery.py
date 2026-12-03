"""Regenerate this batch's catalogue and verify that its links point to real files."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = {"F": "工程与科研", "C": "实用软件", "B": "游戏", "D": "创作工具", "G": "基础系统"}

def main():
    rows = sorted(
        (json.loads(p.read_text()) for p in (ROOT / "projects").glob("*--386df166--*/project.json")),
        key=lambda row: row["slot"],
    )
    slots = [r["slot"] for r in rows]
    if len(set(slots)) != len(slots):
        raise ValueError("duplicate slot")
    out = ["# 本批作品与运行入口", "", f"批次 `{BATCH}`。已列入研发与独立复验记录的项目共 {len(rows)} 项。每条命令在该项目目录执行；保存与整合状态见本批交付回执。", ""]
    for category, label in CATEGORIES.items():
        selected = [row for row in rows if row["category"] == category]
        if not selected:
            continue
        out.extend([f"## {label}", ""])
        for row in selected:
            directory = ROOT / row["project_path"]
            link = "../../../" + row["project_path"] + "/"
            for name in ["README.md", row["demo"], row["review"], row["references"]]:
                if not (directory / name).is_file():
                    raise ValueError(f"missing {directory / name}")
            address = f' 打开 `{row["browse"]}`。' if row.get("browse") else ""
            out.extend([
                f'### {row["slot"]} · {row["title"]}', "",
                row["core_mechanism"] + "。", "",
                f'运行 `{row["run"]}`。{address}{row["verified_scope"]}', "",
                f'[源码与说明]({link}) · [演示或结果]({link}{row["demo"]}) · [独立评审]({link}{row["review"]})', "",
            ])
    body = "\n".join(out)
    location = HERE / "gallery.md"
    if "--check" in sys.argv:
        if location.read_text() != body:
            raise SystemExit("gallery differs from the project records")
    else:
        location.write_text(body)

if __name__ == "__main__":
    main()
