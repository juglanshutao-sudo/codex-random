"""Generate the offline gallery, delivery table and machine-readable manifest."""
import argparse
import json
import showroom
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = {"A": "视觉与交互作品", "B": "完整游戏", "C": "实用独立软件", "D": "创作工具",
              "E": "AI 工作流", "F": "工程与科研", "G": "基础系统"}
GIT = "https://github.com/juglanshutao-sudo/codex-random"


def link(project, label, name):
    return f"[{label}](../../../{project['directory']}/{name})"


def collect():
    entries = []
    for brief in sorted((HERE / "briefs").glob("P*.json")):
        slot = brief.stem
        plan = json.loads(brief.read_text())
        directory = f"{plan['slug']}--{BATCH.split('-')[-1]}--{slot.lower()}"
        p = ROOT / directory
        data = json.loads((p / "project.json").read_text())
        record = json.loads((p / "reviews/acceptance.json").read_text())
        assert data["project_id"] == f"{BATCH}-{slot}" and record["project_id"] == data["project_id"]
        for field in ("demo", "review"):
            assert (p / data[field]).is_file()
        proof = data["showcase"]
        for field in ("evidence", "preview"):
            assert (p / proof[field]).is_file(), (slot, field)
        entries.append(dict(slot=slot, directory=directory, title=data["title"], category=data["category"],
                            mechanism=data["core_mechanism"], status=data["status"], run=data["run"], demo=data["demo"],
                            review=data["review"], versions=record["versions"], reviews=record["reviews"], **proof))
    assert len(entries) == 16
    return entries


def render(entries):
    research = sum(e["exploratory"] for e in entries)
    practical = sum(e["demand_supported"] for e in entries)
    opinions = sum(len(e["reviews"]) for e in entries)
    manifest = dict(batch_id=BATCH, mode="create_batch", projects=entries,
                    totals=dict(projects=len(entries), exploratory=research, demand_supported=practical, final_reviews=opinions))
    gallery = ["# 按用途浏览", "", "[交付报告](report.md) · [机器可读清单](manifest.json)", "",
               "先听 P13 的完整合奏和同句对照，或在 P11 的第四卷交叉核对两种仍成立的谱系。想复现实验，可从 P02 的可调三探头实验台开始。", "",
               "网页作品先在项目说明里查看本地启动命令。PDF、图表、音轨和打印纸样可直接下载。命令均从对应项目目录运行。"]
    for cat, title in CATEGORIES.items():
        group = [e for e in entries if e["category"] == cat]
        if not group:
            continue
        gallery.extend(["", f"## {title}", ""])
        for e in group:
            gallery.extend([f"### {e['slot']} · {e['title']}", "", e["outcome"], "",
                            f"{e['status']}。运行 `{e['run']}`。", "",
                            " · ".join([link(e,"体验成品",e["demo"]),link(e,"成果预览",e["preview"]),
                                       link(e,"源码与依赖","README.md"),link(e,"独立复验",e["review"])]), ""])
    report = [f"# 批次 {BATCH} 交付报告", "",
              f"16 项均已完成 V0 至 V3 开发并通过独立复验。探索研发 {research} 项，有实际需求来源 {practical} 项。四个探索项目各有三份最终独立意见，其他项目各有一份，共 {opinions} 条最终验收关系。P16 又对长词在窄屏断行的问题完成 V4 修订和独立补验。", "",
              f"[整批离线 ZIP]({GIT}/raw/refs/heads/lab/batch-{BATCH}/_lab/batches/{BATCH}/offline.zip) · [可离线筛选的展厅](index.html) · [分类目录与运行命令](gallery.md) · [包含源码版本与评审映射的清单](manifest.json) · [逐项启动核查](entry-audit.json) · [参照与需求证据](reference-audit.json) · [展厅实操记录](showroom-qa/result.json) · [运行环境](environment.md)", "",
              "| 槽位 | 项目和源码 | 类别 | 可体验机制 | 状态与独立意见 | 验证结果 |",
              "|---|---|---|---|---|---|"]
    for e in entries:
        report.append(f"| {e['slot']} | {link(e,e['title'],'README.md')} | {e['category']} | {link(e,'体验',e['demo'])} · {e['mechanism']} | {link(e,e['status'],e['review'])} | {e['outcome']} {link(e,'实测',e['evidence'])} |")
    report += ["", "## 选题与团队", "",
               "本批使用规范 4.1 的 create_batch 模式。初筛目录 1,183 项及 1,120 条在研槽位，以共同登记分支的短事务取得 1434–1449 号。遇到撞题时换用了已有调研的备选，登记前再次检查了远端变动。七类均开放，本批选择其中六类。P05–10 与 P12 计入需求组，其中 P06、07、08、10 属实用软件。逐项档案共核对 51 个具名参照，每项至少三个，另有两篇用户原帖。P08 的一项公开诉求也询问温升率，项目已覆盖阶段时长与豆温对照，温升率仍是差距。P12 与 P16 各有一项外部参照核对到公开索引摘录。", "",
               f"[并发选题与弃选记录](discovery/selection.md) · [需求来源及原始观察](discovery/practical-pool.json) · [共同登记提交]({GIT}/commit/f2fb2e31d487a82b4d85417ee791530cce75a0ae)", "",
               "主智能体负责本批单写 Git、跨项目集成并协助部分 V2/V3 开发。P01–P16 分别有独立项目负责人。调研与设计专项先行提供材料。真实并发上限为主智能体加六名子智能体，项目开发、技术专项与独立评审分波执行。每个项目目录的阶段日志和验收 JSON 可查到冻结版本、负责人与独立签收者。", "",
               "## 验证范围与复现入口", ""]
    for e in entries:
        report.append(f"- {e['slot']} {e['title']}。{e['limit']} {link(e,'阶段记录','STAGES.md')}")
    report += ["", "## 源码与保存", "",
               f"本批所有源码、演示与独立意见均在独立目录中。版本清单记录每项已冻结并接受检验的代码 SHA。独立分支保存开发历史；正常交付分支中的批次目录、源代码目录和全局项目目录用于定位合入结果。完成登记的 evidence_commit 指向对应主分支提交。", "",
               f"[独立开发分支]({GIT}/tree/lab/batch-{BATCH}) · [共同登记与最终保存提交]({GIT}/tree/lab/coordination/registry/{BATCH}) · [远端保存回执]({GIT}/blob/lab/batch-{BATCH}/_lab/batches/{BATCH}/remote-receipt.json) · [仓库总目录](../../catalog/README.md)", "",
               "解压 ZIP 后，或按下面的命令稀疏检出后，在含 16 个项目的根目录运行 `python -m http.server 8000 --bind 127.0.0.1`。浏览器打开 `http://127.0.0.1:8000/_lab/batches/20261202-cfd2505b6a/index.html`。展厅无需互联网，运行各项目 README 中的命令可操作原作。展示页可用本目录的 `python build_showcase.py --check` 重验。", "", "~~~sh", f"git clone --depth 1 --filter=blob:none --sparse {GIT}.git codex-lab", "cd codex-lab", f"git sparse-checkout set --no-cone '/_lab/batches/{BATCH}/' '/*--{BATCH.split('-')[-1]}--p*/'", "~~~"]
    return {"manifest.json":json.dumps(manifest, ensure_ascii=False, indent=2)+"\n",
            "index.html": showroom.render(entries), "gallery.md":"\n".join(gallery).rstrip()+"\n", "report.md":"\n".join(report)+"\n"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for filename, content in render(collect()).items():
        target = HERE / filename
        if args.check:
            if target.read_text() != content:
                parser.exit(1, f"Drift in {filename}\n")
        else:
            target.write_text(content)
