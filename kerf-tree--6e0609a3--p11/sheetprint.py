"""Self-contained UTF-8 print sheets; all dimensions come from verified replay."""
from html import escape


def dims(size):
    return " × ".join(map(str, size))


def table(headers, rows):
    head = "".join(f"<th>{escape(str(x))}</th>" for x in headers)
    body = []
    for row in rows:
        body.append("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in row) + "</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def diagram(w, h, leaves, cuts):
    scale = min(720/w, 365/h)
    sw, sh = w*scale, h*scale
    elements = [f'<svg role="img" aria-label="板材裁切图" viewBox="-4 -4 {sw+8} {sh+8}" '
                f'width="{sw:.2f}" height="{sh:.2f}" xmlns="http://www.w3.org/2000/svg">']
    locators = []
    for index, leaf in enumerate(leaves, 1):
        x, y, lw, lh = [v*scale for v in leaf["rect"]]
        if not lw or not lh:
            continue
        color = "#e2ece8" if leaf["kind"] == "part" else "#f4f0e5"
        elements.append(f'<rect x="{x}" y="{y}" width="{lw}" height="{lh}" fill="{color}" '
                        'stroke="#35433c" stroke-width="0.8"/>')
        cx, cy = x + lw/2, y + lh/2
        text_extent = 4 + 8*len(str(index))
        if lh >= 14 and lw >= text_extent:
            turn = ""
        elif lw >= 14 and lh >= text_extent:
            turn = f' transform="rotate(-90 {cx} {cy})"'
        else:
            # A fixed-size locator remains legible for sub-pixel features.
            # Crosshairs give context; absolute dimensions distinguish near neighbours.
            ax, ay, aw, ah = leaf["rect"]
            vx, vy = 8 + 82*(ax + aw/2)/w, 8 + 48*(ay + ah/2)/h
            locators.append(f'<figure class="locator"><svg width="99" height="65" viewBox="0 0 99 65" '
                            f'role="img" aria-label="图号 {index} 板面位置"><rect x="8" y="8" width="82" '
                            f'height="48" fill="#f1f3ef" stroke="#456"/>'
                            f'<path d="M{vx} 8 V56 M8 {vy} H90" stroke="#48675b" fill="none"/>'
                            f'<circle cx="{vx}" cy="{vy}" r="2.7" fill="#263"/>'
                            f'</svg><figcaption>图号 {index} · {escape(leaf.get("id", "余料"))}<br>'
                            f'左上 ({ax}, {ay}) mm · {aw} × {ah} mm</figcaption></figure>')
            continue
        elements.append(f'<text x="{cx}" y="{cy}" dominant-baseline="central" '
                        f'text-anchor="middle" font-size="12"{turn}>{index}</text>')
    for c in cuts:
        x, y, bw, bh = [v*scale for v in c["band"]]
        elements.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" fill="#49413c"/>')
        if bw == 0 or bh == 0:
            elements.append(f'<path d="M{x},{y} l{bw},{bh}" stroke="#333" stroke-dasharray="3 2"/>')
    drawing = "".join(elements) + "</svg>"
    if locators:
        drawing += "<aside><h3>微小板块定位</h3><p>十字为板块中心在整板中的相对位置，每张定位图独立标注。</p>"
        drawing += "".join(locators) + "</aside>"
    return drawing


def render(job, report):
    total = report["area_mm2"]
    pages = []
    for s in report["sheets"]:
        num = s["no"]
        leaves = [l for l in report["leaves"] if l["sheet"] == num]
        cuts = [c for c in report["cuts"] if c["sheet"] == num]
        lines = [f'<section><header>KERF TREE · 下料工单</header><h1>{escape(s["id"])}'
                 f' · 第 {s["copy"]} 张</h1><p>库存板 {num}　{dims(s["size"])} mm　'
                 f'锯缝 {job.kerf} mm　{len(cuts)} 刀</p>',
                 diagram(*s["size"], leaves, cuts),
                 '<p>左上角为原点，向右为 x，向下为 y。图中编号对应交件与余料表。尺寸以表内毫米值为准。</p>']
        if cuts:
            lines.extend(("<h2>切割顺序</h2><p>先切母板 R。竖切从当前板左缘量，横切从上缘量。"
                          "距边到锯缝近侧。A 在左或上，B 在右或下。</p>",
                          table(["刀", "当前板", "原尺寸 mm", "方向", "距边 mm", "A 尺寸 mm", "B 尺寸 mm"],
                                [(c["no"], c["path"], dims(c["rect"][2:]),
                                  "竖切" if c["axis"] == "V" else "横切", c["offset"],
                                  dims(c["a_size"]), dims(c["b_size"])) for c in cuts])))
        lines.append("<h2>交件与余料</h2>")
        rows = []
        for i, leaf in enumerate(leaves, 1):
            x, y, lw, lh = leaf["rect"]
            label = leaf.get("id", "整板留存" if leaf["kind"] == "unopened" else "余料")
            if lw*lh == 0:
                label = "锯缝至边，无余料"
            rows.append((i, leaf["path"], label, f"{x}, {y}", dims((lw, lh)),
                         "90°" if leaf.get("rotated") else "—"))
        lines.append(table(["图号", "位置", "交件", "左上 x, y", "宽 × 高 mm", "转向"], rows))
        lines.append(f'<footer>整单核算（mm²）　库存 {total["stock"]} = 成品 {total["parts"]} + '
                     f'锯缝 {total["kerf"]} + 余料 {total["offcuts"]} + 整板 {total["unopened"]}</footer></section>')
        pages.append("".join(lines))
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Kerf Tree · 下料工单</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f1efe9;color:#20302c;font:15px system-ui,sans-serif}
section{max-width:860px;margin:20px auto;background:white;padding:32px;overflow-wrap:anywhere}header,footer{color:#455750}
header{letter-spacing:.10em;font-weight:bold}h1{margin:.35em 0}h2{font-size:1.15em;margin:1.4em 0 .3em}
svg{max-width:100%;height:auto;display:block;margin:20px 0}table{border-collapse:collapse;width:100%;font-size:13px}
.locator{display:inline-flex;align-items:center;gap:7px;break-inside:avoid;margin:5px 15px 5px 0}
.locator svg{margin:0}.locator figcaption{font-size:12px}th,td{border-bottom:1px solid #9ba79e;text-align:left;padding:5px}footer{margin-top:22px}
@page{size:A4;margin:13mm}@media print{body{background:white;font-size:10pt}section{padding:0;margin:0;break-before:page}
section:first-of-type{break-before:auto}tr,svg{break-inside:avoid}thead{display:table-header-group}th,td{font-size:9pt}}
</style>""" + "".join(pages) + "</html>\n"
