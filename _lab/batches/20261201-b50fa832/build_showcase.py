"""Build the batch's GitHub-readable showcase from its per-project manifests."""
import json
from collections import Counter
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = dict(A="交互与艺术", B="游戏", C="实用软件", D="创作工具", E="AI 工作流",
                  F="工程科研", G="基础系统")
STATES = {"registered": "已登记", "development": "开发中", "awaiting_review": "待独立审查", "under_review": "独立审查中",
          "reworking": "修正与复验", "verified": "研发验收通过", "delivered": "已交付",
          "branch_saved": "工作分支已保存", "blocked": "阻塞", "replaced": "已替换"}

def link(label, path):
    return f"[{label}](../../../{quote(path, safe='/')})"

def render():
    records = []
    for source in sorted((ROOT / "projects").glob("*/project.json")):
        d = json.loads(source.read_text())
        if d.get("batch_id") == HERE.name:
            records.append(d)
    records.sort(key=lambda d: d["slot"])
    slots = [d["slot"] for d in records]
    if slots != [f"P{n:02}" for n in range(1,17)]:
        raise ValueError(f"Expected distinct and complete slots, received {slots}")
    counts = Counter(d["status"] for d in records)
    finished = [d for d in records if d["status"] == "delivered"]
    intro = ["# 作品与实验 · " + HERE.name, "",
             "从地震台站的仪器时间表、雨量计的翻斗记录，到剧场后台与可复奏的室内乐。本表从每项作品的 project.json 生成。",
             "", " · ".join(f"{STATES.get(k,k)} {v}" for k,v in sorted(counts.items())),
             "", f"已交付 {len(finished)}/16。已交付的探索项目 {sum(d['exploratory'] for d in finished)} 项（要求至少 4 项），"
             f"有需求证据的交付 {sum(bool(d.get('demand_evidence')) for d in finished)} 项（要求至少 4 项）。",
             "", "[交付报告与体验推荐](report.md) · [远端保存记录](release.md) · [开工与查重](start.md) · [候选及淘汰依据](discovery/selection.md) · "
             "[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/"+HERE.name+")",
             "", "| 槽位 | 作品 | 类别 | 可以体验或检验什么 | 状态与材料 |","|---|---|---|---|---|"]
    for d in records:
        path=d["project_path"]
        name=link(d["title_zh"],path+"/")
        evidence=[]
        for label, key in (("启动","instructions"),("样例","demo"),("实测","evidence_path"),("评审","review_path")):
            if key in d:
                evidence.append(link(label,path+"/"+d[key]))
        state=STATES[d["status"]]
        if evidence:
            state+=" · "+" / ".join(evidence)
        intro.append(f"| {d['slot']} | {name} | {CATEGORIES[d['category']]} | {d['summary_zh']} | {state} |")
    return "\n".join(intro)+"\n"

if __name__ == "__main__":
    (HERE/"README.md").write_text(render())
