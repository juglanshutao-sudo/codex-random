"""Build the batch's Markdown exhibition from source metadata and review files."""
import argparse
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = dict(B="游戏", C="实用软件", D="创作工具", F="工程与科研", G="基础系统")
BASE = "https://github.com/juglanshutao-sudo/codex-random"


def render():
    tracking = json.loads((HERE / "tracking.json").read_text())
    rows = []
    for slot, entry in tracking.items():
        directory = ROOT / entry["path"]
        meta = json.loads((directory / "project.json").read_text())
        rows.append((slot, entry, meta, directory))

    done = [s for s, _, m, _ in rows if m["status"] == "已完成"]
    lines = [
        "# 20261202-7cefd08fc5 · 作品与实验",
        "",
        f"已完成 {len(done)}/16 项。四项探索实验中有 {len(set(done) & {'P01','P02','P03','P04'})} 项通过全部交付条件。P05–P08 的四项需求依据分别来自木工含水率、俱乐部帆船计分、影院放映及海报拼印的公开工作流程；其中 {len(set(done) & {'P05','P06','P07','P08'})} 项已完成。",
        "",
        "从仓库根目录运行下列命令。将 P09 换成表里的槽位即可启动对应体验。浏览器项目默认监听本机 8765 端口，用 Ctrl+C 结束。工程和命令行项目会直接输出样例结果；依赖与版本见对应项目说明。",
        "",
        "```sh",
        f"python3 _lab/batches/{HERE.name}/experience.py P09",
        f"python3 _lab/batches/{HERE.name}/run_checks.py P09",
        "```",
        "",
        "想先试玩，可从 P09 的断脊棋局比较两种跳法。想直接观看作品，可看 P10 的原创新片《最后一扇窗》。想复现实验，可从 P03 切换近轴与球面模型，比较两条强度曲线。",
        "",
        "| 槽位 | 作品及运行说明 | 体验与机制 | 状态 | 演示材料 | 独立评审 |",
        "|---|---|---|---|---|---|",
    ]
    for slot, e, m, d in rows:
        prefix = "../../../" + quote(d.name) + "/"
        reports = sorted((HERE / "reviews").glob(f"{slot}-referee_*.md"))
        refs = " · ".join(f"[{r.stem.rsplit('_',1)[1].upper()}](reviews/{r.name})" for r in reports)
        demo = m.get("demo", "README.md")
        lines.append(f"| {slot} | [{m['title']}]({prefix}README.md) · {CATEGORIES.get(m['category'],m['category'])} | {m['core_mechanism']} | {m['status']} | [打开]({prefix}{quote(demo)}) | {refs or '待审'} |")
    lines += ["", "## 版本、来源与范围", "",
          f"共同登记从提交 [5575c47d]({BASE}/commit/5575c47d66cf4774b8aad6b4a7868ba11846cab4) 起占用第 1144 至 1159 号。立项时核对了 1183 条历史索引与在研登记。同事务前新到的四项登记分别为圆周间距检验、格点面积采样、偏币模式竞赛、相邻首位数分布。",
          "",
          "本批主智能体负责登记、整合与保存。16 位负责人各自实现一个项目，评审由独立代理实际执行，同一时间最多七个主、子智能体。需求材料、四方向设计取舍、实测截图、实验原始输出及限制在各作品目录。",
          "",
          "[22 个候选及避重理由](candidates.json) · [环境基线](environment.json) · [研发与验收约定](workflow.md) · [项目版本与可执行检查](tracking.json) · [独立评审报告](reviews/)"]
    # Preserve release/verification facts separately from the generated project listing.
    for file, label in [("validation.md","整合验证与边界"),("delivery.json","远端保存回执")]:
        if (HERE / file).is_file():
            lines += ["",f"[{label}]({file})"]
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = HERE / "report.md"
    content = render()
    if args.check:
        if output.read_text() != content:
            raise SystemExit("Report needs rebuilding")
    else:
        output.write_text(content)
