"""Standalone, printable diagram of the witness or the limiting prefix."""
from html import escape
from construct import profile
from problem import sides
from variations import analyze


def render(problem, proof):
    left, right = sides(problem)
    status = proof["kind"]
    title = {"graph": "A simple realization", "prefix": "A prefix exceeds its capacity",
             "unequal-totals": "The edge totals disagree"}[status]
    content = []
    if status == "graph":
        edges = {tuple(pair) for pair in proof["edges"]}
        content.append(f"<p>{len(left)} left vertices · {len(right)} right vertices · {len(edges)} edges</p>")
        if len(left)*len(right) <= 1500 and len(right) <= 40:
            cols = "".join(f"<th>{escape(v)}<small>{r} required</small></th>" for v,r in right.items())
            content.append(f"<h2>Incidence matrix</h2><p>A filled circle marks an edge. Read across for each left degree and down for each right degree.</p><div><table><tr><th>Left / right</th>{cols}</tr>")
            for u,d in left.items():
                cells = "".join('<td class="dot">●</td>' if (u,v) in edges else "<td>·</td>" for v in right)
                content.append(f"<tr><th>{escape(u)}<small>{d} required</small></th>{cells}</tr>")
            content.append("</table></div>")
        else:
            adjacent = {u: [] for u in left}
            for u,v in sorted(edges):
                adjacent[u].append(escape(v))
            content.append("<h2>Adjacency list</h2><dl>")
            for u in left:
                content.append(f"<dt>{escape(u)} ({left[u]})</dt><dd>{', '.join(adjacent[u]) or 'Isolated'}</dd>")
            content.append("</dl>")
        result = analyze(problem, proof)
        if "chain" in result:
            chain = " ⊆ ".join(escape(name) for name in result["chain"])
            content.append(f"<h2>Unique labelled realization</h2><p>Left neighborhoods are nested: {chain or 'empty chain'}. Every right vertex of degree d must connect to the last d members.</p>")
        else:
            def format_edges(pairs):
                return ", ".join(f"{escape(u)} → {escape(v)}" for u, v in pairs)
            content.append(f'<h2>Another graph fits</h2><p>Remove <b>{format_edges(result["remove"])}</b>. Add <b>{format_edges(result["add"])}</b>. Each of the four endpoints keeps its degree.</p>')
    elif status == "prefix":
        names = ", ".join(escape(x) for x in proof["vertices"])
        content.append(f'<p><strong>{names}</strong> together require {proof["demand"]} edges. Across these {proof["k"]} vertices, the right side can supply at most {proof["capacity"]}.</p>')
        content.append("<h2>Right-side contributions</h2><div><table><tr><th>Right vertex</th><th>Degree</th><th>Prefix capacity</th></tr>")
        for v, n in right.items():
            content.append(f'<tr><th>{escape(v)}</th><td>{n}</td><td>{min(proof["k"],n)}</td></tr>')
        content.append("</table></div>")
    else:
        content.append(f'<p>Left degrees total <strong>{proof["left_total"]}</strong>. Right degrees total <strong>{proof["right_total"]}</strong>. Each edge contributes exactly one degree to each side.</p>')
    if status != "unequal-totals":
        content.append("<h2>Gale–Ryser prefix audit</h2><p>Capacity sums min(k, degree) over the right side. A negative margin proves infeasibility.</p><div><table><tr><th>k</th><th>Added left vertex</th><th>Demand</th><th>Capacity</th><th>Margin</th></tr>")
        for u,k,a,b in profile(left,right):
            css = ' class="negative"' if a>b else ''
            content.append(f"<tr{css}><td>{k}</td><th>{escape(u)}</th><td>{a}</td><td>{b}</td><td>{b-a}</td></tr>")
        content.append("</table></div>")
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} | Degree Witness</title>
<style>
*{{box-sizing:border-box}}body{{margin:0 auto;padding:clamp(18px,5vw,64px);max-width:1000px;background:#f8f6ee;color:#1c302f;font:16px/1.45 system-ui,sans-serif}}header{{border-top:5px solid #184f48;padding-top:12px;color:#245f56;letter-spacing:.1em}}h1,h2{{font-family:Georgia,serif;font-weight:500;line-height:1.2}}h1{{font-size:clamp(32px,6vw,60px);margin:.45em 0}}h2{{margin:1.5em 0 .3em}}div{{overflow:auto}}table{{border-collapse:collapse;text-align:left;background:#fffdfa}}tr{{border-bottom:1px solid #b9c8be}}td,th{{padding:.55em 1em}}td{{font-variant-numeric:tabular-nums;text-align:center}}th{{font-weight:550}}small{{display:block;color:#50635b;font-weight:400}}.negative{{background:#fce1d6;color:#813619}}.dot{{color:#006c59}}dt{{font-weight:bold}}dd{{margin-bottom:.4em}}
</style><header>DEGREE WITNESS</header><main><h1>{title}</h1>{''.join(content)}</main></html>"""
