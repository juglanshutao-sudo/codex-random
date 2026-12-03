"""Render this batch's local exhibit from its frozen source and release records."""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = "https://github.com/juglanshutao-sudo/codex-random"
TYPES = {"F": "实验研究", "C": "实用软件", "D": "创作工具", "B": "推理游戏", "G": "基础系统"}
APP = {"P09": "index.html", "P10": "index.html", "P11": "index.html", "P12": "demo/index.html"}
IMAGES = {
    "P09": "evidence/desktop.png", "P10": "demo/desktop.png",
    "P11": "evidence/v1/desktop.png", "P12": "evidence/desktop.png",
}
RESULTS = [
    ("地下水样本", "demo/groundwater/report.json"), ("误警与漏警图", "demo/operating-rates.png"),
    ("容许限比较图", "demo/attainment.png"), ("排期检验", "demo/inspection.json"),
    ("台站覆盖记录", "demo/observed.json"), ("跨日资格表", "demo/fall-day.csv"),
    ("细网格区域", "demo/one-gap/regions.csv"), ("双色交印凭单", "demo/two-inks/handoff.txt"),
    ("织稿打印册", "demo/weaving-workbook.pdf"), ("纸质案卷", "demo/dossier.pdf"),
    ("换景工作单", "demo/lights-up-called.pdf"), ("校时工作簿", "demo/workbook.pdf"),
    ("改谱轨迹", "demo/edit-session.json"), ("异常展开记录", "evidence/tour.txt"),
    ("不可控反例", "demo/before.counter.json"), ("乱序更新流", "demo/stream.jsonl"),
]
SYNOPSES = [
    "从多报告限的水样中，判断哪些浓度分位数还可以估计。",
    "逐室留出测量值，看共识评分和复测门槛怎样改变误警、漏警。",
    "改变独立批数和格宽，检验 95% 容许上限的实际达成率。",
    "在分期上线日历中删去观测格，检查处理效应还能否与时期区分。",
    "沿真实台站波形追查断档、重叠、重复及修订，返回原始记录偏移。",
    "对比两份测站快照，区分观测修订、资格变更和跨夏令时的缺口。",
    "沿 NOAA 测深文件追查深度与不确定度缺配的连续区域。",
    "从页框、字体、色版和输出意图回查每条交印判断的 PDF 对象。",
    "在布面画图、翻看背面，把同一块图案导出成逐纬提挑表。",
    "依据孔位、表层封记和折线，先保留多解，再用新物证缩小范围。",
    "在亮灯前移动并翻转两台布景车，把每一拍交给对应的工作人员。",
    "对照日晷、车站钟和跨日车次，签出在所有口供下都成立的接力票。",
    "写一份字段描述，用同一规则增量读帧、编辑数值并回写字节。",
    "沿正常与异常控制流验证资源归属，重放漏放或重复释放的路径。",
    "在工期揭晓前作决定，生成在线策略或两种未来间的决策矛盾。",
    "把乱序事实暂存到时间前沿，撤回依赖后核对递归关系的增减。",
]

def render():
    snaps = json.loads((HERE / "snapshots.json").read_text())
    release = json.loads((HERE / "release.json").read_text()) if (HERE / "release.json").exists() else {}
    rows, previews = [], []
    for i, (slot, item) in enumerate(sorted(snaps.items())):
        path = item["path"]
        project = ROOT / path
        info = json.loads((project / "project.json").read_text())
        name = escape(info["title"])
        kind = TYPES[info["category"]]
        revision = list(item["versions"].values())[-1]["commit"]
        github = f"{BASE}/tree/{revision}/{path}"
        result_name, result_file = RESULTS[i]
        if slot in release:
            result_file = release[slot].get("gallery_demo", result_file)
        dst = project / result_file
        if not dst.is_file():
            raise ValueError(f"{slot}: missing demonstration file {result_file}")
        rel = "../../../" + path + "/"
        actions = f'<a href="{rel}{result_file}">{result_name}</a> <a href="{github}">源码与运行</a>'
        if slot in APP:
            if not (project / APP[slot]).is_file():
                raise ValueError(slot)
            actions = f'<a href="{rel}{APP[slot]}">开始体验</a> ' + actions
            preview = release.get(slot, {}).get("screenshot", IMAGES[slot])
            previews.append(f'<a class="sample" href="{rel}{APP[slot]}"><img src="{rel}{preview}" alt="{name}运行画面"><span>{name} <b aria-hidden="true">↗</b></span></a>')
        status = "已独立复验" if slot in release and release[slot].get("review_passed") else "研发中"
        review = f'{BASE}/tree/main/_lab/batches/{HERE.name}/reviews/{slot}'
        if slot in release:
            actions += f' <a href="{review}">评审</a>'
        rows.append(f'<article data-kind="{kind}"><div class="code">{slot}<br>{kind}</div><div class="entry"><h2>{name}</h2><p>{SYNOPSES[i]}</p></div><div class="actions"><small>{status}</small><div>{actions}</div></div></article>')
    controls = ["全部"] + list(TYPES.values())
    buttons = "".join(f'<button type="button" aria-pressed="{str(i == 0).lower()}">{name}</button>' for i,name in enumerate(controls))
    page = (HERE / "gallery-template.html").read_text().replace("<!--SAMPLES-->", "".join(previews)).replace("<!--FILTERS-->",buttons).replace("<!--ROWS-->", "".join(rows))
    (HERE / "index.html").write_text(page)

if __name__ == "__main__":
    render()
