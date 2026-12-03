"""Render this batch's entry points from the checked-in project records."""
from pathlib import Path
import json
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
categories = dict(A="视觉与交互作品", B="游戏", C="实用软件", D="创作工具", F="工程与科研", G="基础系统")

def link(text, target):
    return f"[{text}]({quote(target, safe='/._-')})"

def main():
    rows = []
    for file in ROOT.glob("*--4877--p*/project.json"):
        row = json.loads(file.read_text())
        assert row["batch_id"] == BATCH and row["path"] == file.parent.name
        rows.append(row)
    rows.sort(key=lambda r: r["slot"])
    assert [r["slot"] for r in rows] == [f"P{i:02d}" for i in range(1, 17)]
    lines = ["# 自主研发实验室 · 4877 批次", "", f"批次号 `{BATCH}`。选择下表中的项目名可打开源码和使用说明。", "", "[逐项体验、运行命令与实测结果](delivery.md) · [干净源码试运行](clean-run.md) · [全仓作品索引](../../catalog/README.md) · [选题依据与备选](discovery.md) · [立项数据](candidates.tsv)", ""]
    for code, category in categories.items():
        lines += [f"## {category}", "", "| 槽位与作品 | 可体验的机制 | 状态与入口 |", "| --- | --- | --- |"]
        for r in rows:
            if r["category"] != code:
                continue
            base = "../../../" + r["path"] + "/"
            urls = [link(label, base + r[key]) for key, label in (("demo","演示"),("review","评审")) if r.get(key)]
            lines.append(f"| {link(r['slot']+' '+r['title'], base)} | {r['core_mechanism']} | {r['status']} {' · '.join(urls)} |")
        lines.append("")
    (HERE/"README.md").write_text("\n".join(lines), encoding="utf-8")

if __name__ == "__main__":
    main()
