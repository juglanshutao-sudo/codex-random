"""Build the batch report from the sixteen canonical project records."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = dict(A="视觉艺术", B="游戏", C="实用软件", D="创作工具",
                  E="AI 工作流", F="工程科研", G="基础系统")


def load_projects():
    projects = []
    for file in ROOT.glob("*--1cb6--p*/project.json"):
        item = json.loads(file.read_text())
        if item["batch_id"] != BATCH or file.parent.name != item["project_path"]:
            raise ValueError(f"Wrong project identity: {file}")
        if item["owner"] in item["independent_reviewers"]:
            raise ValueError(f"Author appears in review group: {file}")
        minimum = 3 if item["exploration"] else 1
        if len(set(item["independent_reviewers"])) < minimum:
            raise ValueError(f"Missing independent reviewers: {file}")
        for key in ("demo", "review", "verification"):
            if not (file.parent / item[key]).is_file():
                raise FileNotFoundError(file.parent / item[key])
        projects.append(item)
    projects.sort(key=lambda p: p["slot"])
    if [p["slot"] for p in projects] != [f"P{i:02}" for i in range(1, 17)]:
        raise ValueError("Expected one canonical record for each of P01–P16")
    return projects


def link(project, text, path="README.md"):
    return f"[{text}](../../../{quote(project['project_path'])}/{quote(path)})"


def render():
    projects = load_projects()
    counts = {k: sum(bool(p[k]) for p in projects) for k in ("exploration", "demand_counted")}
    roles = sum(len(p["independent_reviewers"]) for p in projects)
    rows = [
        "# 实验室批次 20261201-1cb6b284", "",
        "## 先体验", "",
        "从 P02 的一条消失的细线看研究反例，从 P05 的同刻踏板样本看设备消息次序怎样改变结果，或打开 P09 从第一块双色灯画开始推理。浏览器游戏可下载项目文件在本地运行；命令行与实验在各自目录中运行。", "",
        "## 项目与复现", "",
        "|槽位|项目|分类|可体验的结果|状态|证据|", "|---|---|---|---|---|---|"]
    for p in projects:
        entry = " · ".join([link(p,"体验或结果",p["demo"]), link(p,"独立评审",p["review"]),
                          link(p,"实测",p["verification"])])
        rows.append(f"|{p['slot']}|{link(p,p['title'])}|{CATEGORIES[p['category']]}|"
                    f"{p['outcome']}|{p['status']}|{entry}|")
    rows.extend(["", "## 图版与上手命令", "",
        "|双墨灯谜 · 双色游程|蓝晒标本 · 原创联印|",
        "|---|---|",
        "|![双墨灯谜实际游玩画面](../../../lantern-nono--1cb6--p09/evidence/v3-desktop.png)|![三张植物接触印相](../../../contact-garden--1cb6--p11/examples/ebb-tide/contact-sheet.png)|",
        "", "在对应的项目目录运行。两款游戏也可以下载表中的离线包。", "",
        "|项目|启动或复现命令|", "|---|---|"])
    rows.extend(f"|{p['slot']} {p['title']}|`{p['run']}`|" for p in projects)
    rows.extend(["", "## 计数与交付依据", "",
        f"收录 16 个项目，含 {counts['exploration']} 项完成实验的探索研究，"
        f"{counts['demand_counted']} 项计入需求配额。需求项的来源和观察范围见项目说明。"
        f"独立评审任务 {roles} 次，按项目和不同评审身份计数，复验不重复计入。", "",
        "主智能体独立维护本批 Git 历史，16 名负责人分波实施，部分负责人交叉评审其他项目。"
        "并发上限为 7，含主智能体。评审查看冻结的提交或有内容摘要的制品，并记录复现命令、反例与修正。"
        "实验结论仅适用于各自已测的数据、参数和运行条件。", "",
        "部分负责人曾遇到宿主用量中断。本批沿用原登记恢复，主智能体补完 P04 的实验说明、P07 的唯一余数归因和 P08 的逐词字幕时钟，P07、P08 分别交由原独立评审重新验证。两款游戏以随仓离线包交付；实际操作与截图来自 Chromium，未发布在线服务。", "",
        "初始工作区、历史对照、并发登记冲突和候选取舍见[选题记录](discovery.md)。"
        "全仓按作品类别浏览的入口见[实验室目录](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)。", ""])
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = HERE / "report.md"
    result = render()
    if args.check:
        if not path.exists() or path.read_text() != result:
            raise SystemExit("Batch report differs from project records")
    else:
        path.write_text(result)


if __name__ == "__main__":
    main()
