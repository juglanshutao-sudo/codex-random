"""Generate this batch's reading and reproduction guide from its verified release ledger."""
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = {"A": "视觉与声音", "B": "游戏", "C": "实用软件", "D": "创作工具", "F": "工程与科研", "G": "基础系统"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def render():
    records = read(HERE / "release.json")
    proposals = read(HERE / "proposals.json")["candidates"]
    lines = [
        "# 20261202-2c70a828 · 作品与复现实验",
        "",
        "下载仓库或批次整包后进入各项目目录，按各自命令运行。运行环境、参数范围、数据来源和外部依赖见项目说明。",
        "各项的证据与复验版本收录在[交付记录](release.json)。[开工与环境](environment.md) · [候选比较与立项](proposals.json)",
        "",
    ]
    for code, category in CATEGORIES.items():
        group = [p for p in proposals if p["category"] == code]
        if not group:
            continue
        lines.extend([f"## {category}", ""])
        for p in group:
            meta = read(ROOT / p["project_path"] / "project.json")
            item = records[p["slot"]]
            directory = "../../../" + quote(p["project_path"]) + "/"
            lines.extend([f"### {p['slot']}　{meta['title']}", "", item["finding"], "",
                          f"[源码与说明]({directory}) · [演示或实验输出]({directory}{quote(meta['demo'])}) · [独立评审]({directory}{quote(meta['review'])})",
                          "", "```sh", meta["run"], "```", ""])
            if item.get("poster"):
                lines.extend([f"![{meta['title']}的实际运行或实验输出]({directory}{quote(item['poster'])})", ""])
    return "\n".join(lines).rstrip()+"\n"


if __name__ == "__main__":
    (HERE / "gallery.md").write_text(render(), encoding="utf-8")
