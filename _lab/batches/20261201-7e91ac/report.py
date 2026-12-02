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
        f"各项目元数据记录受审版本。[批次受验源码]({REPO}/commit/cb5dac1bfb55587e7edbf1a3b5d656140218f3f5) · "
        f"[终验工作树]({REPO}/commit/463f721e809b9299dd6b4b798f60e8a31c5a28fa)。"
        "共同登记中各槽位的 code_version 指向合入 main 的交付提交。",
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
                  "", "## 下载、运行与复验", "",
                  "只取本批时，可从默认分支稀疏检出 16 个项目及其汇总目录。",
                  "", "```sh", f"git clone --filter=blob:none --sparse {REPO}.git lab-7e91ac",
                  "cd lab-7e91ac",
                  "git sparse-checkout set --no-cone '/*--7e91ac--p*/' '/_lab/batches/20261201-7e91ac/'",
                  "```", "",
                  "两款游戏由本地静态服务器提供。在《盐议会》的项目目录执行 "
                  "`python3 -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:8000`。"
                  "《第三轮》使用同一命令，将端口改为 8013。源码与画面素材均随项目交付。",
                  "", "在本报告所在目录执行 `python3 verify.py` 可重跑 16 套项目测试。完整终验使用 "
                  "`python3 verify.py --browser --reproduce`，包含 Chromium 桌面与手机实玩、"
                  "四项研究的数据重演、21 组印样检查和指法模型重训。Linux 环境使用 Python 3、Node.js、"
                  "mpmath、NumPy、Pillow、Playwright、Chromium 和 Inkscape。个别项目的可选制图、制版依赖见其运行说明。"
                  "本次 16 套合计 145 项测试全部通过。《盐议会》在两种视口、"
                  "《第三轮》在三种视口完成浏览器复验，页面脚本错误均为零。[批次终验输出](verification.txt)",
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
