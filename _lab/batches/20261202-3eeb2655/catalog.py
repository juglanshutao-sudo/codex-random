"""Build this batch's browsable index from its project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
GROUPS = {
    "A": "艺术与交互", "B": "游戏", "C": "实用软件", "D": "创作工具",
    "E": "机器学习", "F": "工程与科研", "G": "基础系统",
}


def write_index():
    entries = []
    for path in sorted((ROOT / "projects").glob("*--3eeb--p*/project.json")):
        record = json.loads(path.read_text())
        if record["batch_id"] != BATCH:
            raise ValueError(f"批次不匹配 {path}")
        entries.append((record, path.parent.relative_to(ROOT)))
    slots = [record["slot"] for record, _ in entries]
    if len(entries) != 16 or set(slots) != {f"P{i:02}" for i in range(1, 17)}:
        raise ValueError("应有 16 个不同槽位")
    lines = ["# 本批作品目录", "", "按用途选择项目。各项目首页提供运行方法、作品样本和验证材料。", ""]
    for category, title in GROUPS.items():
        lines.extend([f"## {title}", ""])
        for record, directory in sorted(entries, key=lambda item: item[0]["slot"]):
            if record["category"] == category:
                name = record["title"]
                link = "../../../" + directory.as_posix()
                lines.append(f"- {record['slot']} [{name}]({link}/) · {record['status']}。{record['core_mechanism']}。")
        lines.append("")
    (HERE / "index.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    write_index()
