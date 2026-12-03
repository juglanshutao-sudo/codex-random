"""Build the batch exhibition from the project's checked-in metadata."""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
GROUPS = [
    ("放映与游玩", ("P09", "P10", "P11", "P12")),
    ("工具与实测", ("P05", "P06", "P07", "P08")),
    ("可复现实验", ("P01", "P02", "P03", "P04")),
    ("基础系统", ("P13", "P14", "P15", "P16")),
]
REPOSITORY = "https://github.com/juglanshutao-sudo/codex-random/tree/main/"
CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f4f1e9;color:#252521;
font-family:system-ui,"Noto Sans CJK SC",sans-serif}main{max-width:1150px;margin:auto;padding:24px clamp(18px,5vw,70px) 64px}
a{color:#155b60;text-underline-offset:.23em}a:hover{color:#a64427}a:focus-visible{outline:3px solid #b94d2c;outline-offset:4px}
header{display:flex;align-items:baseline;justify-content:space-between;gap:1em;border-bottom:1px solid #b8b5aa;padding-bottom:15px}
header span{font-size:.84rem;letter-spacing:.04em}.hero{display:grid;grid-template-columns:1fr 1.1fr;align-items:center;gap:5%;margin:40px 0 30px}
h1,h2,h3{font-family:"Noto Serif CJK SC",serif}h1{font-size:clamp(2.5rem,5.8vw,5.1rem);line-height:1.15;margin:.3em 0;color:#193e3a}
.hero p{line-height:1.7;max-width:26em}.hero video{display:block;width:100%;aspect-ratio:8/5;background:#1d2b2a}
figure{margin:0}figcaption{margin-top:10px;font-size:.86rem}nav{display:flex;gap:8px 24px;flex-wrap:wrap;padding:12px 0;border-block:1px solid #b8b5aa}
section{margin-top:36px}h2{font-size:1.65rem;font-weight:600;margin:0 0 10px}article{display:grid;grid-template-columns:minmax(190px,29%) 1fr;gap:4%;padding:17px 0;border-top:1px solid #d5d1c6}
article h3{font-size:1.15rem;margin:0 0 .3em;line-height:1.45}article small{color:#575c56}article p{line-height:1.65;margin:0 0 6px}
.links{display:flex;gap:6px 16px;flex-wrap:wrap}.links a{font-size:.9rem;padding:4px 0}footer{padding-top:28px;margin-top:30px;border-top:1px solid #a8a69b}
@media(max-width:700px){.hero,article{grid-template-columns:1fr}.hero{gap:16px;margin:25px 0}.hero h1{margin:0}.hero p{margin:.5em 0}
article{gap:9px}header{align-items:center}nav{gap:7px 14px}h2{font-size:1.4rem}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""


def build():
    selected = json.loads((HERE / "candidates.json").read_text())["selected"]
    records = {}
    for candidate in selected:
        directory = ROOT / candidate["path"]
        record = json.loads((directory / "project.json").read_text())
        records[record["slot"]] = record
    film = "../../../" + records["P09"]["path"] + "/"
    sections = []
    for index, (label, slots) in enumerate(GROUPS):
        rows = []
        for slot in slots:
            item = records[slot]
            local = "../../../" + item["path"] + "/"
            base = REPOSITORY + item["path"] + "/"
            demo = item.get("demo")
            links = []
            if slot in ("P09", "P10"):
                links.append((local + "index.html", "开始改演" if slot == "P09" else "开始游玩"))
            if demo:
                links.append((local + demo, "打开演示"))
            links.append((base, "源码与运行"))
            if item.get("review"):
                links.append((REPOSITORY + "_lab/batches/" + HERE.name + "/reviews/" + slot + "-acceptance.md", "独立复验"))
            anchors = "".join(f'<a href="{escape(url, quote=True)}">{caption}</a>' for url, caption in links)
            rows.append(f'<article><div><h3>{escape(item["title"])}</h3><small>{slot} · {escape(item["status"])}</small></div>'
                        f'<div><p>{escape(item.get("scope") or item["core_mechanism"])}</p><div class="links">{anchors}</div></div></article>')
        sections.append(f'<section id="group-{index}"><h2>{label}</h2>{"".join(rows)}</section>')
    navigation = "".join(f'<a href="#group-{i}">{label}</a>' for i, (label, _) in enumerate(GROUPS))
    batch_report = REPOSITORY + "_lab/batches/" + HERE.name + "/report.md"
    return f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>自主研发实验室 · 十六件作品</title><style>{CSS}</style>
<main><header><strong>自主研发实验室</strong><span>{HERE.name}</span></header>
<div class="hero"><div><h1>十六件作品</h1><p>看一场可以改演的渡船短片，复算一段望远镜观测，或从一个反例开始读实验。</p></div>
<figure><video controls preload="none" playsinline poster="{film}evidence/act-2.png" src="{film}evidence/last-ferry.mp4" aria-label="最后一班渡船，三幕针幕电影"></video><figcaption>最后一班渡船 · 针幕电影 · 36 秒</figcaption></figure></div>
<nav aria-label="按体验方式浏览">{navigation}</nav>{''.join(sections)}
<footer><a href="{batch_report}">批次报告、运行说明与验证边界</a></footer></main></html>
"""


if __name__ == "__main__":
    (HERE / "index.html").write_text(build(), encoding="utf-8")
