"""Render the batch reading and reproduction guide from each project's own metadata."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SECTIONS = {
    "F": "数值与组合实验",
    "C": "领域工作工具",
    "B": "游戏",
    "A": "文学与交互作品",
    "G": "可执行的系统模型",
    "D": "创作工具",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    briefs = sorted(ROOT.glob("*--28a1--p??/BRIEF.json"), key=lambda p: p.parent.name[-3:])
    assert len(briefs) == 16
    lines = ["# 本批作品与复现入口", "", "点击项目名进入其独立目录。命令均从该项目目录运行。", ""]
    for category, heading in SECTIONS.items():
        lines.extend(["## " + heading, ""])
        for brief in briefs:
            b = load(brief)
            if b["category"] != category:
                continue
            folder = brief.parent
            url = "../../../" + folder.name + "/"
            meta_path = folder / "project.json"
            meta = load(meta_path) if meta_path.exists() else {}
            lines.extend([f"### {b['slot']} · [{b['title']}]({url})", "", b["main_user_action"], ""])
            if meta:
                lines.extend([f"版本 {meta.get('version', '待核')}，研发状态 {meta.get('status', '待核')}。", ""])
                if isinstance(meta.get('run'), str):
                    lines.extend(["```sh", meta["run"], "```", ""])
            links = [f"[立项与参照]({url}BRIEF.json)"]
            for field, label in [('demo','演示或实验结果'), ('review','审查记录')]:
                p = meta.get(field)
                if isinstance(p,str) and (folder / p).is_file():
                    links.append(f"[{label}]({url}{p})")
            lines.extend([" · ".join(links), ""])
    (HERE/"SHOWCASE.md").write_text("\n".join(lines),encoding="utf-8")


if __name__ == "__main__":
    main()
