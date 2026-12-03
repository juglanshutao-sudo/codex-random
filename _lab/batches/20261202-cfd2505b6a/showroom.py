"""Render an offline, self-contained catalogue using the projects' real assets."""
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = {"A": "艺术作品", "B": "游戏", "C": "实用软件", "D": "创作工具",
          "E": "AI 工作流", "F": "工程科研", "G": "基础系统"}

STYLE = """
:root{color-scheme:light;--paper:#f6f4ed;--ink:#222821;--muted:#525c51;--line:#bcbeb1;--accent:#834421;--deep:#243a32}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font-family:Inter,"Noto Sans CJK SC","Microsoft YaHei",sans-serif;line-height:1.55}
main,header,footer{width:min(1260px,calc(100% - 80px));margin:auto}header,footer{display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap}header{border-bottom:1px solid var(--ink);padding:19px 0;font-size:.9rem;font-weight:650}a{color:inherit;text-underline-offset:.24em}
header nav,footer nav,.links{display:flex;gap:1rem;align-items:center;flex-wrap:wrap}h1,h2,h3,p{margin:0}h1,h2,h3{font-family:"Noto Serif CJK SC","Songti SC",STSong,serif}
.hero{display:grid;grid-template-columns:1.15fr .85fr;align-items:center;gap:clamp(24px,5vw,80px);padding:clamp(30px,5vw,70px) 0;border-bottom:1px solid var(--ink)}
h1{font-size:clamp(38px,5.9vw,83px);line-height:1.14;letter-spacing:-.06em;font-weight:800}.hero .edition{font:500 .84rem/1.5 "IBM Plex Mono","Courier New",monospace;letter-spacing:.05em;color:var(--muted);margin-bottom:14px}
.hero .intro{margin-top:23px;max-width:34em;color:var(--muted);font-size:1rem}.spot{display:block;min-width:0;background:var(--deep);color:#fff;text-decoration:none}.spot img{display:block;width:100%;height:clamp(128px,14vw,193px);object-fit:contain;object-position:center;background:#f2f0e8}.spot span{font-size:.9rem;display:block;padding:9px 14px}.spot b{float:right}
.browse{display:flex;align-items:baseline;justify-content:space-between;margin:28px 0 10px;gap:14px}h2{font-size:1.65rem;letter-spacing:-.03em}#count{font:500 .86rem/1.6 "IBM Plex Mono",monospace;color:var(--muted)}
.filters{display:flex;gap:6px;flex-wrap:wrap;padding-bottom:19px;border-bottom:1px solid var(--line)}button{font:inherit;cursor:pointer;color:inherit;background:transparent;border:1px solid var(--line);border-radius:2px;padding:6px 13px;min-height:36px}.filters button[aria-pressed=true]{background:var(--deep);color:#fff;border-color:var(--deep)}button:hover{border-color:var(--ink)}:focus-visible{outline:3px solid #a24f14;outline-offset:3px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:29px 25px;padding:24px 0 38px;align-items:start}.work{min-width:0;border-bottom:1px solid var(--line);padding-bottom:13px}.work[hidden]{display:none}.preview{display:grid;place-items:center;aspect-ratio:1.87;background:#e7e8df;overflow:hidden;border:1px solid #c7c9bd;color:var(--ink);text-decoration:none}.preview img{width:100%;height:100%;object-fit:contain;min-height:0}.preview pre{margin:0;padding:12px;width:100%;font:clamp(9px,.85vw,14px)/1.6 "IBM Plex Mono",monospace;color:#e5ede3;background:#263c35;align-self:stretch;overflow:hidden;white-space:pre-wrap;overflow-wrap:anywhere}
.meta{display:flex;justify-content:space-between;gap:12px;color:var(--muted);font-size:.78rem;margin:11px 0 3px}.meta .slot{letter-spacing:.04em;font-family:"IBM Plex Mono",monospace}h3{font-size:clamp(24px,2.15vw,33px);line-height:1.38;letter-spacing:-.035em}h3 a{text-decoration:none}h3 a:hover{text-decoration:underline}.mechanism{margin:.5rem 0 12px;font-size:.94rem}
summary{cursor:pointer;font-weight:600;color:var(--accent);font-size:.9rem;min-height:32px}details p,details .links{font-size:.88rem;margin:.6rem 0}details .links{gap:6px 14px}details code{display:block;overflow-wrap:anywhere;background:#e9eae2;padding:7px 9px;margin-top:4px;font: .84rem/1.5 "IBM Plex Mono",monospace}.status{color:var(--muted)}footer{border-top:1px solid var(--ink);padding:17px 0 25px;color:var(--muted);font-size:.86rem}
@media(max-width:880px){main,header,footer{width:calc(100% - 40px)}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.hero{gap:25px}}
@media(max-width:570px){main,header,footer{width:calc(100% - 32px)}header{font-size:.79rem;gap:4px;padding:13px 0}header nav{gap:10px}.hero{grid-template-columns:1fr;gap:17px;padding:26px 0 20px}.hero .edition{margin-bottom:6px}.hero .intro{margin-top:11px;font-size:.92rem}.spot img{height:105px}.spot span{padding:5px 9px;font-size:.78rem}.grid{grid-template-columns:1fr;gap:24px;padding-top:16px}.browse{margin-top:18px}.filters{gap:5px;padding-bottom:12px}.filters button{font-size:.85rem;padding:5px 9px;min-height:35px}h3{font-size:27px}.preview pre{font-size:12px}}
"""

SCRIPT = """
const filterButtons = Array.from(document.querySelectorAll('.filters button'));
const works = Array.from(document.querySelectorAll('.work'));
for (const button of filterButtons) {
  button.addEventListener('click', () => {
    const category = button.dataset.filter;
    for (const choice of filterButtons) choice.setAttribute('aria-pressed', String(choice === button));
    let visible = 0;
    for (const work of works) {
      work.hidden = category !== 'all' && work.dataset.category !== category;
      if (!work.hidden) visible++;
    }
    document.getElementById('count').textContent = visible + ' 项作品';
  });
}
"""


def url(entry, name):
    return "../../../" + quote(entry["directory"] + "/" + name, safe="/-._~")


def asset(entry):
    path = entry["preview"]
    if Path(path).suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}:
        return f'<img src="{url(entry, path)}" alt="{escape(entry["title"])}的实际成果预览">'
    if Path(path).suffix.lower() == ".txt":
        text = (ROOT / entry["directory"] / path).read_text(encoding="utf-8")
        sample = "\n".join(text.strip().splitlines()[:9])
        return "<pre>" + escape(sample) + "</pre>"
    return "<span>查看实际成品预览</span>"


def card(entry):
    slot = escape(entry["slot"])
    cat = entry["category"]
    demo = url(entry, entry["demo"])
    title = escape(entry["title"])
    sources = url(entry, "README.md")
    review = url(entry, entry["review"])
    evidence = url(entry, entry["evidence"])
    return f"""<article class="work" id="{slot}" data-category="{escape(cat)}">
<a class="preview" href="{url(entry, entry["preview"])}" aria-label="查看{title}预览">{asset(entry)}</a>
<div class="meta"><span class="slot">{slot} · {LABELS[cat]}</span><span>{escape(entry["status"])}</span></div>
<h3><a href="{demo}">{title}</a></h3><p class="mechanism">{escape(entry["mechanism"])}</p>
<details><summary>运行与复验</summary><p>{escape(entry["outcome"])}</p>
<p>在项目目录运行<code>{escape(entry["run"])}</code></p><div class="links"><a href="{demo}">作品入口</a><a href="{sources}">源码说明</a><a href="{evidence}">实测记录</a><a href="{review}">独立复验</a></div>
<p class="status">{escape(entry["limit"])}</p></details></article>"""


def render(entries):
    """Produce a deterministic offline page. All asset paths resolve inside the repository."""
    counts = Counter(e["category"] for e in entries)
    controls = [f'<button type="button" data-filter="all" aria-pressed="true">全部 {len(entries)}</button>']
    for category, name in LABELS.items():
        if counts[category]:
            controls.append(f'<button type="button" data-filter="{category}" aria-pressed="false">{name} {counts[category]}</button>')
    featured = next(e for e in entries if e["slot"] == "P13")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>作品展厅 · {HERE.name}</title><style>{STYLE}</style></head><body>
<header><span>Codex 自主研发实验室</span><nav aria-label="批次资料"><a href="report.md">交付报告</a><a href="manifest.json">项目清单</a></nav></header>
<main><section class="hero" aria-labelledby="heading"><div><p class="edition">批次 {HERE.name}</p><h1 id="heading">作品展厅</h1>
<p class="intro">收录 {len(entries)} 项创作。点击项目名打开作品，展开「运行与复验」查看命令、实测和独立意见。</p></div>
<a class="spot" href="{url(featured, featured["demo"])}"><img alt="第三部在水下的对照音频频谱" src="{url(featured, featured["preview"])}"><span>试听《第三部在水下》<b aria-hidden="true">↗</b></span></a></section>
<div class="browse"><h2>按类别查阅</h2><span id="count" aria-live="polite">{len(entries)} 项作品</span></div><div class="filters" role="group" aria-label="按类别筛选">{"".join(controls)}</div>
<div class="grid">{"".join(card(e) for e in entries)}</div></main>
<footer><span>{HERE.name}</span><nav><a href="gallery.md">文本展厅</a><a href="environment.md">运行环境</a><a href="#heading">回到页首 ↑</a></nav></footer>
<script>{SCRIPT}</script></body></html>
"""
