"""Model railroad switch list desk. Standard library, no remote services."""
import argparse
import hashlib
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

from ledger import Ledger, current_bill, direction_for, prepare

ROOT = Path(__file__).resolve().parent
STYLE = (ROOT / "style.css").read_text()
LABEL = {"pick":"取车", "drop":"送达"}


def esc(s):
    return html.escape(str(s), quote=True)


def form(op, no, cursor, caption, cid="", direction=1, quiet=False):
    values = dict(op=op, no=no, cursor=cursor, cid=cid, direction=direction)
    values["token"] = hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()
    fields = "".join(f'<input type="hidden" name="{key}" value="{esc(val)}">' for key, val in values.items())
    return f'<form method="post" action="/event">{fields}<button class="{"quiet" if quiet else ""}">{esc(caption)}</button></form>'


def manifest(run):
    bits = []
    for i, station in enumerate(run["route"]):
        rows = []
        for job in run["jobs"]:
            if job[0] != i:
                continue
            _, op, cid, track, cargo, face = job
            marked = "已登记" if job in run["receipts"] else ("未登记" if run["closed"] else "待登记")
            rows.append(f'<li><span class="tag">{LABEL[op]}</span>{esc(cid)} · {esc(track)} · {esc(cargo)} · 面 {face} · {marked}</li>')
        bits.append(f'<div class="man"><h3>{i+1:02d}　{esc(station)}</h3><ul>{"".join(rows) or "<li>本班无计划取送</li>"}</ul><small>计划离站车长 {run["lengths"][i]} 尺</small></div>')
    if run["refused"]:
        reasons = "".join(f'<li>{esc(s)} · {esc(c)} · {esc(r)}</li>' for s,c,r in run["refused"])
        bits.append(f'<div class="man"><h3>留置与拒派</h3><ul class="reject">{reasons}</ul></div>')
    return "".join(bits)


def page(state, message="", error=False, static=False):
    lay = state["layout"]
    run = state["run"] or prepare(state, direction_for(lay))
    fresh = state["run"] is None
    closed = run["closed"]
    i, no, route = run["cursor"], run["no"], run["route"]
    cars = lay["cars"]
    aboard = [c for c in cars if c["track"] is None]
    length = sum(c["length"] for c in aboard)
    mode = "待开班" if fresh else ("已交班" if closed else "作业中")
    station = lay["at"]
    marker = "".join(f'<li class="{"active" if k==i else ""}" {"aria-current=step" if k==i else ""}>{esc(s)}</li>' for k,s in enumerate(route))
    rows = []
    for job in (j for j in run["jobs"] if j[0] == i):
        _, op, cid, track, cargo, face = job
        if job in run["receipts"]:
            control = '<span class="status">✓ 已登记</span>'
        elif static or fresh or closed:
            control = f'<span class="small">{("预计" + LABEL[op]) if fresh else "未登记"}</span>'
        else:
            control = form(op, no, i, "登记" + LABEL[op], cid)
        rows.append(f'<div class="job"><div><strong>{esc(cid)}</strong><small>{LABEL[op]} · {esc(track)} · {esc(cargo)} / 面 {face}</small></div>{control}</div>')
    if not rows:
        rows.append('<div class="job">本站无计划取送。</div>')
    controls=[]
    if static:
        hint = "班单快照 · 回执状态以导出时为准。"
    elif fresh or closed:
        for d, steps in [(1, lay["stations"]),(-1, lay["stations"][::-1])]:
            if steps.index(station) < len(steps) - 1:
                controls.append(form("open",state["shift"]+1,0, f'开启第 {state["shift"]+1} 班 → {steps[-1]}',direction=d))
        hint = "开班后按现场实际情况登记取车和送达。"
    else:
        if i+1 < len(route):
            controls.append(form("next",no,i,"抵达下一站 · " + route[i+1],quiet=True))
        controls.append(form("close",no,i,"在本站交班",quiet=i+1<len(route)))
        hint = "交班时按送达回执翻面；未送达车保留位置与本程运单。"
    cards=[]
    for car in cars:
        dest, cargo, hold = current_bill(car)
        cards.append(f'<article class="card"><b class="carname">{esc(car["id"])}</b><p>{esc(car["owner"])} · {esc(car["type"])} · {car["length"]} 尺 · 第 {car["face"]}/4 面</p><p>现址　{esc(car["track"] or ("列上 · "+station))}<br>送往　{esc(dest)}<br>货载　{esc(cargo)}</p><small>最早可取　班 {car["ready"]} · 交付后留 {hold} 班</small></article>')
    archives="".join(f'<details class="man"><summary>第 {old["no"]} 班 · {esc(old["route"][0])} → {esc(old["route"][old["cursor"]])} · {len(old["receipts"])} 张作业回执</summary>{manifest(old)}</details>' for old in reversed(state["archive"]))
    feedback=f'<p class="result {"error" if error else ""}" role="status">{esc(message)}</p>' if message else ''
    onlist="".join(f'<li>{esc(c["id"])} · {c["length"]} 尺</li>' for c in aboard)
    handoff_heading = "实际交班站" if closed else "实际停站"
    print_consist = f'<section class="print-handoff"><h2>{handoff_heading} · {esc(station)}</h2><p>实际编组 · {len(aboard)} 辆 · {length} 尺</p>'
    print_consist += ('<ul>' + onlist + '</ul>' if aboard else '<p>空编组</p>') + '</section>'
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(lay["name"])} · 下一班货列</title><style>{STYLE}</style>
    <header><div class="wrap top"><div class="brand"><span class="mark" aria-hidden="true">≋</span>下一班货列</div><nav><a href="#manifest">分站清单</a><a href="#cards">车卡</a><a href="#archive">交班簿</a></nav></div></header>
    <main class="wrap">{feedback}<div class="mast"><div><p class="kicker">{esc(lay["train"])}　/　{esc(mode)}</p><h1>{esc(lay["name"])}</h1><p class="sub">{esc(route[0])} → {esc(route[-1])}　·　{len(route)} 个作业站</p></div><div class="issue"><small>作业班次</small>№ {no:02d}</div></div>
    {print_consist}<ol class="route" aria-label="本站与行车方向">{marker}</ol><div class="grid"><section class="sheet"><div class="sheethead"><div><div class="number">STOP {i+1:02d} / {len(route):02d}</div><h2 class="station">{esc(station)}站</h2></div><span class="small">本站取送</span></div><div class="sheetbody">{"".join(rows)}</div><div class="end"><div class="toolbar">{"".join(controls)}</div><p class="small">{hint}</p></div></section>
    <aside class="ticket"><div class="number">CONSIST / {esc(lay["train"])}</div><h2>实际编组</h2><div class="numbers"><div><b>{len(aboard):02d}</b><small>辆在列</small></div><div><b>{length}</b><small>尺已占用</small></div></div><div class="rail"><i style="width:{length/lay["limit"]*100:.3f}%"></i></div><small>列长上限 {lay["limit"]} 尺 · 余 {lay["limit"]-length} 尺</small>{('<ul class="cars">'+onlist+'</ul>') if onlist else ''}</aside></div>
    <section class="section" id="manifest"><div class="line"><h2>分站取送清单</h2><button class="quiet screen" onclick="window.print()">打印班单</button></div>{manifest(run)}</section>
    <section class="section" id="cards"><h2>当前车卡</h2><div class="tiles">{"".join(cards) or "车册为空"}</div></section>
    <section class="section archive" id="archive"><h2>交班簿</h2>{archives or "<p class=small>首班交班后显示回执与未完成作业。</p>"}</section></main></html>'''


def server(ledger, port):
    class Handler(BaseHTTPRequestHandler):
        def send_html(self, status, content):
            data = content.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/":
                self.send_error(404)
                return
            params = parse_qs(url.query)
            self.send_html(200, page(ledger.state(), params.get("msg",[""])[0]))

        def do_POST(self):
            if self.path != "/event":
                self.send_error(404)
                return
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size < 16384:
                    raise ValueError("表单长度无效")
                vals = {k:v[0] for k,v in parse_qs(self.rfile.read(size).decode(), keep_blank_values=True).items()}
                msg = ledger.event(vals["token"],vals["op"],int(vals["no"]),int(vals["cursor"]),vals["cid"],int(vals["direction"]))
            except (ValueError, KeyError) as exc:
                self.send_html(409, page(ledger.state(), str(exc), True))
                return
            self.send_response(303)
            self.send_header("Location","/?" + urlencode({"msg":msg}))
            self.end_headers()
    return ThreadingHTTPServer(("127.0.0.1",port), Handler)


def main():
    parser = argparse.ArgumentParser(description="单列车四面运单交班台")
    parser.add_argument("--db",default="waybill.sqlite",help="SQLite 班簿路径")
    parser.add_argument("--layout",default=ROOT/"layout.json",help="新班簿的 JSON 车册")
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--export",choices=["json","html"],help="导出当前完整业务状态或打印班单到标准输出")
    args=parser.parse_args()
    try:
        ledger=Ledger(args.db,args.layout)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"载入失败：{exc}\n")
    if args.export:
        state = ledger.state()
        print(page(state, static=True) if args.export == "html" else json.dumps(state,ensure_ascii=False,indent=2))
    else:
        with server(ledger,args.port) as httpd:
            print(f"打开 http://127.0.0.1:{httpd.server_port}",flush=True)
            httpd.serve_forever()


if __name__ == "__main__":
    main()
