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
    "[环境、协作与验收命令](coordination.md) · [候选比较](discovery/README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-8e47ad13) · [全仓分类索引](../../catalog/README.md)",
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
    demo = record.get("demo")
    if demo and demo != "README.md" and (project / demo).is_file():
        links.append(f"[体验或数据](../../../{path}/{demo})")
    if (project / "STAGES.md").is_file():
        links.append(f"[迭代](../../../{path}/STAGES.md)")
    if list((project / "reviews").glob("*.md")):
        links.append(f"[独审](../../../{path}/reviews/)")
    lines.append(f"| [{record['slot']} · {record.get('title',record['name'])}](../../../{path}/) | {record['category']} | {record['core_mechanism']} | {record['status']} | {' · '.join(links)} |")
lines.extend(["", "A 视觉艺术，B 游戏，C 实用软件，D 创作工具，E AI 工作流，F 工程科研，G 基础系统。研究判定以各项目的适用范围与复现实验为准。", ""])
if all((ROOT / r["project_path"] / "verify.sh").exists() for r in records):
    lines.extend(["## 建议先体验", "",
                  "- 打开石库的 index.html，从第一关开始；第三关需要收回已经用过的石子。campaign.pdf 可独立游玩。[石库](../../../pebble-vault--8e47ad13--p09/)",
                  "- 打开牛顿三联画，选择同一起点对照三版轨道，再用遮罩找出迭代预算内尚未判定的像素。[根的交换](../../../newton-portraits--8e47ad13--p14/edition/)",
                  "- 先听《上水》的完整录音，再调整谱中拾音位置，重录并比较第二谐波。[拨弦乐谱与音轨](../../../comb-score--8e47ad13--p10/)",
                  "", "## 复核", "",
                  "在仓库根目录运行 `python3 _lab/batches/20261201-8e47ad13/verify_batch.py`。每个项目都复制到单独的临时目录后运行。若只验证某项，在命令末尾加槽位，如 P04。数值研究的性能观测来自各项目记录的软硬件条件。",
                  ""])
if (HERE / "verification.json").is_file():
    receipts = json.loads((HERE / "verification.json").read_text())
    lines.extend([f"本批最终独立副本复核中，{sum(r['returncode'] == 0 for r in receipts)}/{len(receipts)} 个退出码为零。[每项精确文件摘要和运行输出](verification.json)", ""])
(HERE / "report.md").write_text("\n".join(lines))
