"""Render the batch gallery using its claims and committed project metadata."""
import csv
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = dict(A="交互艺术", B="游戏", C="实用软件", D="创作工具", E="AI", F="工程科研", G="基础系统")
def cell(text):
    return str(text).replace("|", "／").replace("\n", " ")
def render():
    claims = json.loads((HERE/"registration.json").read_text())["records"]
    with (HERE/"discovery/selected.tsv").open() as file:
        selected = {row[0]: row for row in csv.reader(file, delimiter="\t")}
    lines = ["# 实验室批次 20261201-e9485e", "",
             "16 个选题于共同登记序号 594–609 生效。下表按槽位排列。项目名称指向源码和使用说明，验证材料指向运行输出或可复现的结果。", "",
             "[批次报告](report.md) · [默认分支总索引](../../catalog/) · [登记回执](registration.json) · [角色与版本](roles.json) · [选题比较](discovery/) · [执行环境](environment.json)", "",
             "| 槽位 | 作品与类别 | 核心机制 | 研发状态 | 运行与证据 |", "| --- | --- | --- | --- | --- |"]
    for claim in claims:
        slot, folder = claim["slot"], claim["project_path"]
        row = selected[slot]
        root = ROOT/folder
        meta = root/"project.json"
        if not meta.is_file():
            lines.append(f"| {slot} | {row[1]} · {CATEGORIES[row[2]]} | {cell(row[5])} | 已登记 | [归属](registration.json) |")
            continue
        data = json.loads(meta.read_text())
        name = data.get("name") or data.get("title") or row[1]
        link = "../../../"+quote(folder)+"/"
        evidence = data.get("evidence", [])
        if isinstance(evidence, str):
            evidence = [evidence]
        evidence = [s for s in evidence if isinstance(s,str) and (root/s).is_file()]
        reviews = root/"docs/reviews"
        demo = data.get("demo")
        links = " · ".join(f'[{cell(Path(file).name)}]({link}{quote(file)})' for file in evidence[-2:])
        if demo and (root/demo).is_file():
            links = f"[演示或样本]({link}{quote(demo)}) · " + links
        links = f"[运行说明]({link}README.md) · " + links
        if reviews.is_dir() and any(reviews.glob("*.md")):
            links += f" · [评审]({link}docs/reviews/)"
        status = {"review_pending":"独立评审中"}.get(data["status"],data["status"])
        lines.append(f"| {slot} | [{cell(name)}]({link}) · {CATEGORIES[row[2]]} | {cell(row[5])} | {cell(status)} | {links.strip(' ·')} |")
    lines.extend(["", "## 按用途浏览", ""])
    for cat, description in CATEGORIES.items():
        projects = [f"[{claim['slot']} · {selected[claim['slot']][1]}](../../../{claim['project_path']}/)"
                    for claim in claims if selected[claim['slot']][2] == cat]
        lines.append(f"- **{description}**　" + " · ".join(projects))
    return "\n".join(lines)+"\n"

if __name__ == "__main__":
    (HERE/"README.md").write_text(render())
