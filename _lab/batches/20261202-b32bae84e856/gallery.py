"""Build the batch's Markdown gallery from project metadata and review receipts."""
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REGISTRATION = json.loads((HERE / "registration.json").read_text())
HIGHLIGHTS = json.loads((HERE / "highlights.json").read_text())
CATEGORIES = dict(A="视觉与交互", B="游戏", C="实用软件", D="创作工具",
                  E="AI 工作流", F="工程与科研", G="基础系统")


def cell(value):
    return str(value).replace("|", r"\|").replace("\n", " ")


def gallery():
    rows = ["# 批次作品与复现入口", "",
            "从题目进入源码与运行说明。阶段以保存的评审记录为准。", "",
            "| 项目 | 类别 | 操作或研究问题 | 体验与证据 | 独立复验结果 | 阶段 |",
            "|---|---|---|---|---|---|"]
    reviews_file = HERE / "acceptance.json"
    reviews = json.loads(reviews_file.read_text()) if reviews_file.exists() else {}
    for claim in REGISTRATION["slots"]:
        slot = claim["slot"]
        project = ROOT / claim["path"]
        record = project / "project.json"
        if not record.is_file():
            rows.append(f"| [{slot} 立项约定](briefs/{slot}.md) | "
                        f"{CATEGORIES[claim['category']]} | 见立项约定 | — | — | 已登记 |")
            continue
        data = json.loads(record.read_text())
        if data.get("project_id") != claim["project_id"]:
            raise ValueError(f"identity mismatch for {slot}")
        rel = "../../../" + quote(claim["path"]) + "/"
        name = cell(data.get("title") or data.get("name") or claim["path"])
        mechanism = cell(data.get("core_mechanism") or data.get("summary") or "")
        entry = f"[{slot} {name}]({rel}README.md)"
        links = []
        demo = data.get("demo")
        if isinstance(demo, str) and (project / demo).is_file():
            links.append(f"[体验]({rel}{quote(demo)})")
        sample = HIGHLIGHTS[slot]
        if not (project / sample["path"]).is_file():
            raise FileNotFoundError(sample["path"])
        links.append(f"[{sample['label']}]({rel}{quote(sample['path'])})")
        state = reviews.get(slot, {})
        for key, label in (("review", "评审"), ("sample", "样例")):
            value = state.get(key)
            if value:
                if not (HERE / value).is_file():
                    raise FileNotFoundError(value)
                links.append(f"[{label}]({quote(value)})")
        stage = cell(state.get("status") or data.get("status") or "在研")
        rows.append(f"| {entry} | {CATEGORIES[claim['category']]} | {mechanism} | "
                    f"{' · '.join(links) or '见运行说明'} | {cell(state.get('conclusion') or '待复验')} | {stage} |")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    (HERE / "gallery.md").write_text(gallery())
