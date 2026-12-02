"""Render or check this batch report from canonical per-project metadata."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
REPO = "https://github.com/juglanshutao-sudo/codex-random"
CATEGORIES = dict(A="视觉艺术", B="游戏", C="实用软件", D="创作工具", E="AI 工作流", F="工程科研", G="基础系统")


def render():
    records = {}
    for path in ROOT.glob("*--7e91ac--p*/project.json"):
        item = json.loads(path.read_text())
        if item["batch_id"] != BATCH:
            raise ValueError(f"Wrong batch: {path}")
        slot = item["slot"]
        if slot in records:
            raise ValueError(f"Duplicate {slot}")
        for field in ("review", "demo"):
            if not (path.parent / item[field]).is_file():
                raise ValueError(f"Missing {path.parent / item[field]}")
        if item["slot"].lower() != path.parent.name[-3:]:
            raise ValueError(f"Directory and slot disagree: {path}")
        if item["owner"] in item["reviewers"]:
            raise ValueError(f"Owner counted as independent reviewer: {slot}")
        if len(set(item["reviewers"])) < (3 if item["research"] else 1):
            raise ValueError(f"Insufficient independent reviews for {slot}")
        records[slot] = (path.parent, item)
    lines = [
        f"# 批次 {BATCH}",
        "",
        "工作分支为 lab/20261201-7e91ac。项目采用独立目录，表中的运行说明、演示和评审均随源码保存。"
        "代码版本记录在项目元数据与独立评审中。最终交付的远端提交见 Git 历史。",
        "",
        f"[共同登记]({REPO}/tree/lab/coordination/registry/{BATCH}) · "
        f"[选题与环境](discovery.md) · [全库分类索引]({REPO}/blob/main/_lab/catalog/README.md)",
        "",
        "| 槽位 | 作品与运行说明 | 类别 | 体验与机制 | 完成状态 | 演示或原始结果 | 独立评审 |",
        "|---|---|---|---|---|---|---|",
    ]
    for n in range(1, 17):
        slot = f"P{n:02d}"
        if slot not in records:
            lines.append(f"| {slot} | | | | 进行中 | | |")
            continue
        path, x = records[slot]
        base = "../../../" + path.name + "/"
        lines.append(f"| {slot} | [{x['title']}]({base}README.md) | {CATEGORIES[x['category']]} | "
                     f"{x['core_mechanism']} | {x['version']} {x['status']} | [实测]({base}{x['demo']}) | "
                     f"[{len(x['reviewers'])} 人]({base}{x['review']}) |")
    research = sum(item["research"] for _, item in records.values())
    demand = sum(item["demand_evidence"] for _, item in records.values())
    lines.extend(["", f"具备项目验收记录的槽位 {len(records)}/16，探索 {research} 项，有需求依据 {demand} 项。",
                  "在 Linux 工作区中，主智能体与子智能体合计最多同时占用 7 个槽位。"
                  "16 个项目各有一名负责人，P16 另有一名语料协作者。四项研究各有三名独立评审，其余每项各有一名。"
                  "每项的负责人、评审者、冻结版本和复验结论见对应目录。",
                  "", "## 从哪里开始", "",
                  "- 玩一局《盐议会》，试试少征一次盐税后是否还能履行下一季的配给承诺。手机与桌面均可操作。",
                  "- 打开 The Estuary 的三张印样和逐像素反射阶数图，比较同一只鹭如何沿不同光路重复出现。",
                  "- 在 Cycle Lens 重放 7,200 条轨迹，查阅再生法在主条件下取得优势却未达到名义覆盖率的原因。",
                  "", "研究结论限于各自的固定模型与样本。比重示例是模拟测量；指法标签由项目编写，未由钢琴教师验证。"
                  "实物竖琴、场地自行车运动员及镜室装置未参与测试。两个网页游戏在本地 Chromium 实际运行。",
                  "", "在本目录执行 `python3 verify.py` 可重跑 16 套项目测试。完整终验使用 "
                  "`python3 verify.py --browser --reproduce`，包含 Chromium 桌面与手机实玩、"
                  "四项研究的数据重演、21 组印样检查和指法模型重训。需要各项目列明的依赖。"
                  "[批次终验输出](verification.txt)",
                  "", "重建或核对本报告：在本目录运行 `python3 report.py` 或 `python3 report.py --check`。"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = HERE / "report.md"
    result = render()
    if args.check:
        if not path.is_file() or path.read_text() != result:
            raise SystemExit("Batch report is stale")
    else:
        path.write_text(result)
