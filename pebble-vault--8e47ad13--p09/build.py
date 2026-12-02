"""Build a self-contained HTML campaign and separate machine-checkable proofs."""
import argparse
import json
from math import dist
from pathlib import Path

from vault import Board, LEVELS, ROOT, certificate


def shorten(a, b, radius):
    d = dist(a, b)
    return " ".join(f"{x + radius * (y - x) / d:.2f}" for x, y in zip(a, b))


def diagram(level):
    marker = "tip" + level["id"]
    paths = []
    for child, parents in level["parents"].items():
        for parent in parents:
            a, b = level["xy"][parent], level["xy"][child]
            curve = level["routes"].get(parent + child)
            p, q = (curve[:2], curve[2:]) if curve else (b, a)
            start = shorten(a, p, 19)
            end = shorten(b, q, 25 if child == level["goal"] else 20)
            route = "C " + " ".join(map(str,curve)) if curve else "L"
            paths.append(f'<path class="edge" d="M {start} {route} {end}" marker-end="url(#{marker})"/>')
    nodes = []
    for name, (x, y) in level["xy"].items():
        seal = '<circle class="seal" r="21"/>' if name == level["goal"] else ''
        nodes.append(f'<g class="node" role="button" tabindex="0" data-name="{name}" aria-label="{name}" transform="translate({x} {y})"><circle r="23" fill="transparent"/>{seal}<circle class="disk" r="16"/><text text-anchor="middle" y="5.5">{name}</text></g>')
    return f'<svg class="graph" viewBox="0 0 475 210" role="group" aria-label="依赖图"><defs><marker id="{marker}" markerWidth="7" markerHeight="7" refX="7" refY="3.5" orient="auto" markerUnits="userSpaceOnUse"><path class="arrow" d="M0 0 L7 3.5 L0 7 Z"/></marker></defs>{"".join(paths+nodes)}</svg>'


def sheet(level, par):
    n, title, goal = level["id"], level["title"], level["goal"]
    next_id = f'{int(n)+1:02}'
    grid = "".join(f"<span>{i:02}</span>" for i in range(1,31))
    return f"""<section class="sheet" id="room-{n}"><header class="head"><div><div class="kicker">PEBBLE VAULT / 石库关图</div><h1>{title}</h1><p>{level['subtitle']}</p></div><div class="number">{n}</div></header>
<div class="brief"><div><b>准备</b>从空图开始，备三颗石子。</div><div><b>放石</b>全部入箭起点有石，方可放一颗。无入箭可直接放。</div><div><b>取石</b>任选一颗取回。一手只放或取一颗。</div></div>
<div class="diagram"><div class="graph-head"><b>路线图</b><span>双圈 {goal} 放上石子即过关</span></div>{diagram(level)}<p class="legend"><span>→ 依赖方向</span><span>◎ 目标</span></p></div>
<div class="play"><div class="tally"><span class="rack"></span><span class="count"></span><div><button class="undo">撤回一手</button><button class="coach">问下一手</button></div></div><div><div class="trace"></div><p class="message" aria-live="polite"></p><span class="win" hidden>通关</span> <a class="page-link" href="#room-{next_id}" hidden>下一关 →</a></div></div>
<details><summary>翻看本关提示</summary><p>{level['hint']}</p></details>
<div class="paper-log"><h2>落石手记</h2><p>用小石子摆放，或在圆中圈记占位、擦除取石。每手记一次，放 A 记 +A，取 A 记 −A。</p><div class="ledger">{grid}</div><footer>□ 已开门　 共 ______ 手　　最短挑战 {par} 手</footer></div>
<div class="folio"><span>石库 ｜ 三石纸笔战役</span><span>最短挑战 {par} 手　 ·　 {n} / 04</span></div></section>"""


def build(dest):
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'proofs').mkdir(exist_ok=True)
    sheets, tabs, policy = [], [], {}
    for n, level in LEVELS.items():
        board = Board(level, level['cap'])
        cert = certificate(board)
        policy[n] = {board.labels(state): advice for state, advice in board.advice().items()}
        (dest / 'proofs' / (n + '.json')).write_text(json.dumps(cert, indent=2) + '\n')
        sheets.append(sheet(level, len(cert['moves'])))
        tabs.append(f'<a data-tab="{n}" href="#room-{n}" aria-label="第{n}关 {level["title"]}">{n} {level["title"]}</a>')
    style = (ROOT/'web/style.css').read_text()
    script = (ROOT/'web/game.js').read_text()
    doc = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>石库 · 三石纸笔战役</title><style>{style}</style><body>
<header class="mast"><div class="bar"><div class="brand"><svg viewBox="0 0 30 35" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="2" d="M2 32V15Q2 2 15 2T28 15V32ZM8 32V16Q8 9 15 9T22 16V32Z"/></svg>石库 <small>PEBBLE<br>VAULT</small></div><div class="tools"><a href="campaign.pdf" download>下载纸笔册</a><button id="print">打印四关</button></div></div></header>
<main><nav class="tabs" aria-label="关卡"><span class="tab-label">选关</span>{''.join(tabs)}</nav>{''.join(sheets)}</main><script id="policy" type="application/json">{json.dumps(policy,separators=(",",":"))}</script><script id="data" type="application/json">{json.dumps(list(LEVELS.values()),ensure_ascii=False)}</script><script>{script}</script></body></html>"""
    (dest/'index.html').write_text(doc)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT)
    build(parser.parse_args().out)
