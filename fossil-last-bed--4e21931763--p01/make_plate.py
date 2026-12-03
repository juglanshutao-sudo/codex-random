"""Embed measured CSV results and plotted layer geometry in an offline figure."""
import csv
import json
from pathlib import Path
from lastbed import analyze, read_inputs

here = Path(__file__).parent
profile, heights = read_inputs(here/"data/effort.csv", here/"data/fossils.csv")
sample = analyze(profile, heights)
rows = list(csv.DictReader((here/"evidence/coverage.csv").open()))
names = {"uniform": "全段等努力", "thin": "尾段努力降至 12%", "near_zero": "尾段努力降至 1%", "hidden_loss": "漏记保存率下降"}
def axis_y(z):
    return 315 - 2.1*float(z)

svg = ['<svg class="column" viewBox="0 0 400 345" role="img" aria-label="合成剖面层位图：八次发现均在40米以下，真实端点80米，米制上界47.3米，努力上界100.5米">',
       '<defs><pattern id="sand" width="10" height="7" patternUnits="userSpaceOnUse"><path d="M0 6h3m3-4h2" stroke="#9a8570" stroke-width="1"/></pattern><pattern id="silt" width="8" height="9" patternUnits="userSpaceOnUse"><path d="M0 2h8" stroke="#b3a496" stroke-width="1"/></pattern></defs>',
       '<g font-family="sans-serif" font-size="13" fill="#303a31"><text x="10" y="26">高度 / m</text><text x="116" y="26">剖面</text><text x="220" y="26">观测与上界</text>']
for z in range(0,121,20):
    y=axis_y(z)
    svg.append(f'<text x="53" y="{y+4}" text-anchor="end">{z}</text><path d="M64 {y}H204" stroke="#d6d1c8"/>')
for lo, hi, rate in profile.beds:
    y=axis_y(hi)
    svg.append(f'<rect x="85" y="{y}" width="98" height="{float(hi-lo)*2.1}" fill="{("#dfcdae" if rate==1 else "#eae2d5")}"/><rect x="85" y="{y}" width="98" height="{float(hi-lo)*2.1}" fill="url(#{("sand" if rate==1 else "silt")})"/>')
for i,z in enumerate(heights):
    svg.append(f'<circle cx="{103+(i%4)*18}" cy="{axis_y(z)}" r="3.6" fill="#273d33" stroke="#fff" stroke-width=".9"/>')
for label,z,color,dash in [("努力上界",sample["upper"]["effort"]["to_m"],"#176354",""),("真实端点",80,"#303a31","5 4"),("米制上界",sample["upper"]["metres"]["to_m"],"#a3442d",""),("末现",max(heights),"#303a31","2 3")]:
    y=axis_y(z)
    svg.append(f'<path d="M179 {y}h34" stroke="{color}" stroke-width="2" stroke-dasharray="{dash}"/><text x="220" y="{y+4}" fill="{color}">{label}　{z:.1f} m</text>')
svg.append('</g></svg>')
panels=[]
for n in (3,8,20):
    lines=[]
    for scenario,name in names.items():
        pair={r["method"]:r for r in rows if r["scenario"]==scenario and int(r["n"])==n}
        e,m=pair["effort"],pair["metres"]
        ec,mc,beyond=(float(v)*100 for v in (e["coverage"],m["coverage"],e["outside_fraction"]))
        def fraction(row, numerator, denominator):
            return f"{int(row[numerator]):,}/{int(row[denominator]):,}"
        def detail(row, method):
            finite = int(row["finite"])
            cond = (f'{float(row["finite_conditional_coverage"]):.1%}' if finite else '无有限结果')
            return (f'<tr><th scope="row">{method}</th><td>{fraction(row,"covered","repeats")}</td>'
                    f'<td>{fraction(row,"finite","repeats")}<br>{float(row["finite_fraction"]):.1%}</td>'
                    f'<td>{fraction(row,"finite_covered","finite")}<br>{cond}</td></tr>')
        finite = int(e["finite"])
        cond = f'{float(e["finite_conditional_coverage"]):.1%}' if finite else '无有限结果'
        lines.append(f'''<div class="row"><b>{name}</b>
<div class="bars"><div class="bar"><i style="width:{ec}%"></i><span>{ec:.1f}%</span></div>
<div class="bar metre"><i style="width:{mc}%"></i><span>{mc:.1f}%</span></div></div>
<div class="out">努力法越过 120 m　<strong>{beyond:.1f}%</strong>　·　窗口内给出上界　<strong>{float(e["finite_fraction"]):.1%}</strong></div>
<div class="out">有限上界中覆盖　<strong>{fraction(e,"finite_covered","finite")}（{cond}）</strong></div>
<details><summary>核对两种方法的分母</summary>
<table><thead><tr><th>方法</th><th>覆盖/全部</th><th>有限/全部</th><th>覆盖/有限</th></tr></thead>
<tbody>{detail(e,"努力")}{detail(m,"按米")}</tbody></table></details></div>''')
    panels.append(f'<section id="n{n}" class="count-panel" aria-label="{n} 次发现的覆盖率" {"hidden" if n!=8 else ""}>'+"".join(lines)+'</section>')

cluster_rows = list(csv.DictReader((here/"evidence/clusters.csv").open()))
cluster_panels = []
for delta in ("0.00025", "0.02"):
    lines = []
    for k in (1, 2, 4, 8):
        pair = {r["method"]: r for r in cluster_rows if r["offset"]==delta and int(r["independent_events"])==k}
        def cell(row):
            return f'<td>{float(row["coverage"]):.1%}<small>{int(row["covered"]):,}/{int(row["repeats"]):,}</small><small>越窗 {int(row["outside"])/int(row["repeats"]):.1%}</small></td>'
        lines.append(f'<tr><th scope="row">{k}</th>{cell(pair["all_specimens"])}{cell(pair["one_per_event"])}</tr>')
    cluster_panels.append(f'<table class="cluster-panel" data-offset="{delta}" {"hidden" if delta!="0.00025" else ""}><thead><tr><th>独立事件</th><th>计入全部 8 件</th><th>每事件取首件</th></tr></thead><tbody>{"".join(lines)}</tbody></table>')
template = (here/"plate.template").read_text()
(here/"demo.html").write_text(template.replace("@@CHART@@","".join(svg)).replace("@@ROWS@@","".join(panels)).replace("@@CLUSTERS@@","".join(cluster_panels)))
