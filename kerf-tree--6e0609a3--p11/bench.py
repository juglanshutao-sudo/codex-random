"""Linear cut tickets for the bench. Audit uses the order and tape alone."""
from collections import Counter
from html import escape

from job import fields, require


def make_tape(job, report):
    tickets = {(s["no"], "R"): f'S{s["no"]}' for s in report["sheets"]}
    ops = []
    for c in report["cuts"]:
        n, sheet, path = c["no"], c["sheet"], c["path"]
        ops.append(dict(op="cut", ticket=tickets[sheet, path], size=c["rect"][2:],
                        no=n, axis=c["axis"], offset=c["offset"],
                        a_size=c["a_size"], b_size=c["b_size"]))
        for side in "AB":
            tickets[sheet, path + side] = f"K{n}{side}"
    for leaf in report["leaves"]:
        path = (leaf["sheet"], leaf["path"])
        if leaf["kind"] == "part":
            op = dict(op="deliver", id=leaf["id"], rotated=leaf["rotated"])
        else:
            op = dict(op="keep")
        ops.append(dict(op, ticket=tickets[path], size=leaf["rect"][2:]))
    return {"schema": "kerf-bench/1", "order_sha256": job.digest, "operations": ops}


def equal_size(raw, w, h):
    return (type(raw) is list and len(raw) == 2 and all(type(i) is int for i in raw)
            and raw == [w, h])


def audit(job, tape):
    fields(tape, ("schema", "order_sha256", "operations"), "bench tape")
    require(tape["schema"] == "kerf-bench/1" and tape["order_sha256"] == job.digest,
            "bench tape does not match this order")
    ops = tape["operations"]
    require(type(ops) is list and len(ops) <= 10000, "invalid bench operation list")
    live = {f"S{i}": (i, 0, 0, s.w, s.h) for i, s in enumerate(job.sheets, 1)}
    demand = {p.id: p for p in job.parts}
    counts = Counter()
    totals = dict(stock=sum(s.w*s.h for s in job.sheets), parts=0, kerf=0, offcuts=0, unopened=0)
    steps = []
    for row, op in enumerate(ops, 1):
        require(type(op) is dict and type(op.get("ticket")) is str, f"row {row}: missing ticket")
        ticket = op["ticket"]
        require(ticket in live, f"row {row}: ticket {ticket!r} is unavailable or already used")
        sheet, x, y, w, h = live.pop(ticket)
        require(equal_size(op.get("size"), w, h), f"{ticket}: wrong workpiece dimensions")
        kind = op.get("op")
        if kind == "cut":
            fields(op, ("op", "ticket", "size", "no", "axis", "offset", "a_size", "b_size"), ticket)
            n = len(steps) + 1
            require(type(op["no"]) is int and op["no"] == n, f"{ticket}: cuts out of sequence")
            axis, at = op["axis"], op["offset"]
            require(axis in ("V", "H") and type(at) is int and min(w, h) > 0, f"{ticket}: invalid cut")
            k = job.kerf
            extent, span = (w, h) if axis == "V" else (h, w)
            far = extent - at - k
            require(at >= 0 and far >= 0 and max(at, far) > 0 and (k > 0 or min(at, far) > 0),
                    f"{ticket}: cut leaves the workpiece")
            if axis == "V":
                a, b = (sheet, x, y, at, h), (sheet, x + at + k, y, far, h)
            else:
                a, b = (sheet, x, y, w, at), (sheet, x, y + at + k, w, far)
            for side, rect in (("A", a), ("B", b)):
                label = f"K{n}{side}"
                require(equal_size(op[side.lower()+"_size"], rect[3], rect[4]),
                        f"{label}: printed output dimensions disagree with cut")
                live[label] = rect
            steps.append(dict(op, sheet=sheet, origin=[x, y]))
            totals["kerf"] += k*span
        elif kind == "deliver":
            fields(op, ("op", "ticket", "size", "id", "rotated"), ticket)
            name, rotated = op["id"], op["rotated"]
            require(type(name) is str and name in demand and type(rotated) is bool, f"{ticket}: invalid part")
            p = demand[name]
            require((p.rotate or not rotated) and ((w,h) == ((p.h,p.w) if rotated else (p.w,p.h))),
                    f"{ticket}: finished dimensions or grain disagree with order")
            counts[name] += 1
            totals["parts"] += w*h
        elif kind == "keep":
            fields(op, ("op", "ticket", "size"), ticket)
            totals["unopened" if ticket.startswith("S") else "offcuts"] += w*h
        else:
            raise ValueError(f"{ticket}: unknown operation")
    require(not live, "unaccounted workpiece tickets: " + ", ".join(live))
    require(counts == Counter({p.id: p.qty for p in job.parts}), "delivery quantities disagree with order")
    require(totals["stock"] == sum(totals[k] for k in ("parts","kerf","offcuts","unopened")),
            "bench material balance mismatch")
    return {"steps": steps, "counts": dict(counts), "area_mm2": totals}


def dimensions(size):
    return " × ".join(map(str, size))


def destination(op):
    if op["op"] == "cut":
        return f'留给第 {op["no"]} 刀'
    if op["op"] == "deliver":
        turned = "（转 90°）" if op["rotated"] else ""
        return f'交件 {escape(op["id"])}{turned}'
    return "锯缝至边，无实体" if 0 in op["size"] else "留存"


def cards(job, tape, checked):
    consumers = {op["ticket"]: op for op in tape["operations"]}
    blocks = []
    for i, sheet in enumerate(job.sheets, 1):
        steps = [op for op in checked["steps"] if op["sheet"] == i]
        groups = [steps[j:j+3] for j in range(0, len(steps), 3)] or [[]]
        for group in groups:
            body = [f'<section><header>KERF TREE · 逐刀操作卡</header>'
                    f'<h1>{escape(sheet.id)} · 第 {sheet.copy} 张</h1><p>原板签 S{i}　'
                    f'{sheet.w} × {sheet.h} mm　锯缝 {job.kerf} mm　'
                    f'订单 {job.digest[:12]}</p>']
            if not group:
                op = consumers[f"S{i}"]
                body.append(f'<article>本板无需切割。<b>S{i}</b> · {destination(op)}'
                            f' · {dimensions(op["size"])} mm</article>')
            for op in group:
                n, axis, offset = op["no"], op["axis"], op["offset"]
                d = 0 if axis == "V" else 1
                extent, far = op["size"][d], op["b_size"][d]
                edge, motion = ("左", "向右") if axis == "V" else ("上", "向下")
                px, band = 500*offset/extent, 500*job.kerf/extent
                body.append(f'<article data-cut="{n}"><h2>第 {n} 刀　取 {escape(op["ticket"])}'
                            f' · {dimensions(op["size"])} mm</h2><p>从当前板<b>{edge}缘{motion}量 {offset} mm</b>'
                            f' 到锯缝近侧。当前板左上角在原板的坐标为 ({op["origin"][0]}, {op["origin"][1]}) mm。</p>'
                            f'<svg viewBox="-1 -1 502 16" role="img" aria-label="沿量距方向的 A、锯缝、B 剖面">'
                            f'<rect width="500" height="14" fill="#e9e5d8"/>'
                            f'<rect width="{px:.6f}" height="14" fill="#9bbbad"/>'
                            f'<rect x="{px:.6f}" width="{band:.6f}" height="14" fill="#38453d"/>'
                            f'<path d="M{px:.6f} 0v14" stroke="#263e31" stroke-width="1"/>'
                            f'<rect width="500" height="14" fill="none" stroke="#405047"/></svg>'
                            f'<p class="equation">沿量距方向　A {offset} + 锯缝 {job.kerf} + B {far} = {extent} mm</p>')
                for side in "AB":
                    ticket = f"K{n}{side}"
                    after = consumers[ticket]
                    body.append(f'<div class="result"><b>{ticket}</b>　{dimensions(after["size"])} mm'
                                f'　{destination(after)}</div>')
                body.append('<p class="check">□ 已核尺寸　 □ 已标两侧去向</p></article>')
            body.append('</section>')
            blocks.append("".join(body))
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Kerf Tree · 逐刀操作卡</title>
<style>
*{box-sizing:border-box}body{background:#eeeee8;color:#202e28;margin:0;font:15px system-ui,sans-serif}
section{background:white;max-width:800px;margin:1em auto;padding:24px;overflow-wrap:anywhere}
h1{font-size:24px;margin:5px 0}header,.check,.equation{color:#41574b}article{border-top:2px solid #617e6c;padding:8px 0}
h2{font-size:18px;margin:5px 0}p,.result{margin:6px 0}svg{display:block;max-width:100%;width:500px;height:auto}
@page{size:A4;margin:13mm}@media print{body{background:white;font-size:12pt}section{margin:0;padding:0;break-before:page}
section:first-of-type{break-before:auto}article{break-inside:avoid;padding:11px 0}h2{font-size:15pt}}
</style>""" + "".join(blocks) + "</html>\n"
