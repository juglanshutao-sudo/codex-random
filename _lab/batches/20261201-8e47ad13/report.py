"""Refresh this batch's landing page from its project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
records = sorted((json.loads(p.read_text()) for p in ROOT.glob("*--8e47ad13--p*/project.json")), key=lambda d: d["slot"])
assert [r["slot"] for r in records] == [f"P{i:02}" for i in range(1, 17)]
lines = [
    "# 自主研发实验室 · 20261201-8e47ad13",
    "",
    "登记序号 962–977。工作从 main 的 36bfbe02 启动，共同登记事务 8804b674 经远端回读确认。开发使用独立 Linux 工作树，同期最多 6 个子任务与 1 名主智能体。代码、样本及实验结果随项目独立保存。",
    "",
    "[候选比较](discovery/README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-8e47ad13) · [全仓分类索引](../../catalog/README.md)",
    "",
    "| 项目 | 类别 | 可以体验或核查什么 | 当前验收状态 | 入口 |",
    "|---|---|---|---|---|",
]
for record in records:
    path = record["project_path"]
    project = ROOT / path
    links = []
    if (project / "README.md").is_file():
        links.append(f"[说明](../../../{path}/README.md)")
    if (project / "STAGES.md").is_file():
        links.append(f"[迭代](../../../{path}/STAGES.md)")
    if list((project / "reviews").glob("*.md")):
        links.append(f"[独审](../../../{path}/reviews/)")
    lines.append(f"| [{record['slot']} · {record['name']}](../../../{path}/) | {record['category']} | {record['core_mechanism']} | {record['status']} | {' · '.join(links)} |")
lines.extend(["", "A 视觉艺术，B 游戏，C 实用软件，D 创作工具，E AI 工作流，F 工程科研，G 基础系统。研究判定以各项目的适用范围与复现实验为准。", ""])
(HERE / "report.md").write_text("\n".join(lines))
