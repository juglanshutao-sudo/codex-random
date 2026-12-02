"""Refresh this batch's landing page from its project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
records = sorted((json.loads(p.read_text()) for p in ROOT.glob("*--8e47ad13--p*/project.json")), key=lambda d: d["slot"])
assert [r["slot"] for r in records] == [f"P{i:02}" for i in range(1, 17)]
observations = {
    "P01": "同均值、同方差的两种交期，要达到 95% 服务水平分别需 17 和 21 件。另给出可复算的最坏分布。",
    "P02": "同一库中先释放旧快照可回填 65/129 帧，先释放新快照仅 1/129。另有四种检查点的八组观测。",
    "P03": "43,008 次配对试验有逐次数据。靠近排名分界时，512 点样本仍有约 36%–38% 选错。",
    "P04": "六个前瞻等长样本的峰值比均超过 22 倍。另保留 4→64 词、完整矩阵更省内存的反例。",
    "P05": "用 TeX 实际排字核对定点字距，导出字体改版中受影响的字偶和具体指令位置。",
    "P06": "2025 年 I09N 航次的 3,760 瓶样可逐格定位字段、质量旗和源行。",
    "P07": "实测地震数据片段重建逐道清册。同长度文件更改第二道的坐标，审计能定位变动字段。",
    "P08": "在真实 MOD 中回读槽 1 的全部 20 个物理引用，展开播放次序后对应 21 处。",
    "P09": "四关最短解分别为 5、9、9、17 步。偏离最短路线仍可从当前局面求解，另附可打印 PDF。",
    "P10": "由 65 个音符生成 18.257 秒乐曲。虚拟播放设备回读的 402,570 帧与主带逐帧相符。",
    "P11": "连续拼接留出组判对 13/16 段，漏掉两处真实交接。可查看每段竞争解释并保存人工修订。",
    "P12": "42 例由独立参考验证余式与乘子恒等式，含 20 个非成员和 22 个成员。",
    "P13": "按序检索重复符号排列。20,160 个排列、30,651 个前缀及 60 个随机窗口与穷举一致。",
    "P14": "三幅 512×512 版画共用一个可选轨道起点，实测默认轨道 17 步，另图标出未判定像素。",
    "P15": "恢复二维整数格在原始步长中的系数。独审复算 10,611 个目标，其中 9,532 份不可达反证都通过逐项验算。",
    "P16": "从盾面笔画定位源行，改稿后导出并重开含源 SVG。独审复算四区反色，3,089 个应换色采样全部吻合。",
}
lines = [
    "# 自主研发实验室 · 20261201-8e47ad13",
    "",
    "登记序号 962–977。工作从 main 的 36bfbe02 启动，共同登记事务 8804b674 经远端回读确认。开发使用独立 Linux 工作树，同期最多 6 个子任务与 1 名主智能体。代码、样本及实验结果随项目独立保存。",
    "",
    "[环境、协作与验收命令](coordination.md) · [候选比较](discovery/README.md) · [共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-8e47ad13) · [全仓分类索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)",
    "",
    "| 项目 | 类别 | 独特机制 | 实测结果 | 当前验收状态 | 入口 |",
    "|---|---|---|---|---|---|",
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
    lines.append(f"| [{record['slot']} · {record.get('title',record['name'])}](../../../{path}/) | {record['category']} | {record['core_mechanism']} | {observations[record['slot']]} | {record['status']} | {' · '.join(links)} |")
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
    revision = receipts[0].get("verified_commit")
    if revision:
        lines.extend([f"由 Git 归档导出已提交的源码 [{revision[:12]}](https://github.com/juglanshutao-sudo/codex-random/commit/{revision})，再从独立副本逐项测试。", ""])
    research = sum(r["exploratory"] is True for r in records)
    demand = sum(bool(r.get("demand_evidence")) for r in records)
    reviews = sum(len(r["review_files"]) for r in records)
    lines.extend([f"探索研发 {research} 项（P01–P04），有明确需求证据的实用软件 {demand} 项（P05–P08）。16 位负责人分别承担一个项目，独立评审留存 {reviews} 份项目报告。四项研究均由三名互相独立的评审分别检查文献与范围、方法与实现、复现与反例。", "",
                  "声音使用虚拟播放设备复核，纸本通过 PDF 实际栅格化检查。文稿交接的边界漏报和文本对齐的小样本内存反例保存在项目结果中。", ""])
    lines.extend([f"本批最终独立副本复核中，{sum(r['returncode'] == 0 for r in receipts)}/{len(receipts)} 个退出码为零。[每项精确文件摘要和运行输出](verification.json)", ""])
if (HERE / "delivery.md").is_file():
    lines.extend(["[远端交付回执与固定提交](delivery.md)", ""])
if (HERE / "p04-review-closeout.md").is_file():
    lines.extend(["[P04 文献与范围评审对四倍阈值记录时间的最终核对](p04-review-closeout.md)", ""])
(HERE / "report.md").write_text("\n".join(lines))
