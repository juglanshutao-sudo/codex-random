"""Render the Markdown experience directory from this batch's canonical metadata."""
from pathlib import Path
import argparse
import json
import os

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
TYPES = dict(A="视觉与交互", B="游戏", C="实用软件", D="创作工具", E="AI", F="工程与科研", G="基础系统")


def table_text(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def render():
    selected = json.loads((BATCH / "selection.json").read_bytes())
    rows = ["# 实验室批次 20261202-b2cfc3913f", "",
            "从项目目录执行表中的命令。点击作品名称可查看依赖、输入样例、来源与适用范围。", "",
            "| 槽位 | 作品与类别 | 核心机制 | 运行与体验 | 状态与评审 |",
            "|---|---|---|---|---|"]
    for candidate in selected:
        directory = ROOT / candidate["path"]
        link = os.path.relpath(directory, BATCH).replace(os.sep, "/")
        source = directory / "project.json"
        data = json.loads(source.read_bytes()) if source.exists() else {}
        title = table_text(data.get("title", candidate["title"]))
        name = f"[{title}]({link}/) · {TYPES[candidate['category']]}" if data else f"{title} · {TYPES[candidate['category']]}"
        experience = "待验证"
        if data.get("run") and data.get("demo"):
            experience = f"`{table_text(data['run'])}` · [演示]({link}/{data['demo']})"
        state = table_text(data.get("status", "已登记"))
        if data.get("review"):
            state += f" · [评审]({link}/{data['review']})"
        mechanism = table_text(data.get("core_mechanism", candidate["mechanism"]))
        rows.append(f"| {candidate['slot']} | {name} | {mechanism} | {experience} | {state} |")
    rows += ["", "[登记依据与分工](START.md) · [立项及参照](selection.json) · [备选池](candidates.json) · [仓库分类索引](../../catalog/README.md)", ""]
    if (BATCH / "report.md").exists():
        rows += ["[批次实测、提交与交付记录](report.md)", ""]
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = render()
    destination = BATCH / "README.md"
    if args.check:
        if destination.read_text() != result:
            raise SystemExit("Batch experience directory is stale.")
    else:
        destination.write_text(result)
