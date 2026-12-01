"""Portable, offline text and vector reports for one strip."""
from decimal import Decimal as D
from html import escape
import re

STATUS = {"unique": "唯一交点", "plateau": "平台区间", "multiple": "多解",
          "out_of_range": "超出实测范围", "ok": "可计算",
          "unresolved_endpoints": "端点无唯一交点", "reversing_interval": "区间存在回退"}
ISSUE = {"below_base": "低于底灰", "plateau": "相邻等密度", "reversal": "密度回退"}


def md(value):
    return re.sub(r"([\\`*_{}\[\]()#+|!~\-])", r"\\\1", escape(value))


def span_text(query):
    return "、".join(l if l == r else f"[{l}, {r}]" for l, r in query["logH_ranges"]) or "—"


def summary(config, result):
    g = result["gradient"]
    return (f"{config['name']} · {len(result['curve'])} 个曝光阶梯 · 底灰 {result['base']}\n"
            + "\n".join(f"净密度 {q['density']} → {STATUS[q['status']]}  {span_text(q)}"
                        for q in result["targets"])
            + f"\n区间平均梯度 {g['value'] or '—'}  {STATUS[g['status']]}\n"
            + f"诊断 {len(result['diagnostics'])} 条")


def report(config, result, digest):
    g = result["gradient"]
    lines = [f"# {md(config['name'])}", "",
             f"曝光轴为{md(config['scale'])}。底片片基加灰雾密度为 **{result['base']}**。"
             f"底灰依据为{md(config['base_source'])}。", "",
             "![净密度随对数曝光的变化](curve.svg)", "", "## 目标净密度", "",
             "| 净密度 | 判读 | logH 交点或闭区间 |", "|---:|---|---|"]
    for q in result["targets"]:
        lines.append(f"| {q['density']} | {STATUS[q['status']]} | {span_text(q)} |")
    lines.extend(["", "## 区间平均梯度", "",
                  f"下端点取净密度 {g['low']['density']}，logH {span_text(g['low'])}"
                  f"（{STATUS[g['low']['status']]}）。",
                  f"上端点取净密度 {g['high']['density']}，logH {span_text(g['high'])}"
                  f"（{STATUS[g['high']['status']]}）。",
                  f"割线 ΔD / ΔlogH 为 **{g['value'] or '—'}**（{STATUS[g['status']]}）。",
                  "", "## 阶梯诊断", ""])
    for issue in result["diagnostics"]:
        lines.append("- " + ISSUE[issue["code"]] + " · " + " → ".join(map(md, issue["steps"])))
    if not result["diagnostics"]:
        lines.append("各相邻阶梯的净密度严格递增，且均在底灰以上或与其相等。")
    calibration = config.get("calibration")
    lines.extend(["", "## 实测明细", ""])
    if calibration is not None:
        lines.extend([f"无遮挡入射 logH 为 {md(calibration['incident_logH'])}。各阶 logH 等于此值减去楔密度 Dw。",
                      "", "| 阶梯 | Dw | logH | 读数 D | 净密度 D |", "|---|---:|---:|---:|---:|"])
    else:
        lines.extend(["| 阶梯 | logH | 读数 D | 净密度 D |", "|---|---:|---:|---:|"])
    for p in result["curve"]:
        wedge_cell = f" {p['wedge_density']} |" if calibration is not None else ""
        lines.append(f"| {md(p['step'])} |{wedge_cell} {p['logH']} | {p['raw']} | {p['net']} |")
    if calibration is not None:
        lines.extend(["", f"楔校准表 SHA-256 为 `{calibration['sha256']}`。"])
    lines.extend(["", f"输入 CSV 的 SHA-256 为 `{digest}`。", ""])
    return "\n".join(lines)


def svg(config, result):
    points = [(D(p["logH"]), D(p["net"])) for p in result["curve"]]
    xmin, xmax = points[0][0], points[-1][0]
    ymin = min(D(0), *(y for x, y in points))
    ymax = max(D(0), *(y for x, y in points))
    if ymax == ymin:
        ymax = ymin + 1

    def px(x):
        return float(78 + (x - xmin) * 640 / (xmax - xmin))

    def py(y):
        return float(292 - (y - ymin) * 230 / (ymax - ymin))

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 360" role="img" aria-labelledby="title desc">',
             f'<title id="title">{escape(config["name"])} · D–logH</title>',
             '<desc id="desc">Dots are measured net densities. Lines interpolate consecutive measurements. '
             'Open circles mark unique target crossings. Axes show log exposure and net optical density.</desc>',
             '<rect width="760" height="360" fill="#fffdf5"/>',
             '<g font-family="sans-serif" font-size="13" fill="#2a3029">',
             '<text x="32" y="35" font-size="17">Net optical density</text>']
    for i in range(5):
        x = xmin + (xmax - xmin) * i / 4
        y = ymin + (ymax - ymin) * i / 4
        parts.extend([f'<path d="M{px(x):.2f} 62V292M78 {py(y):.2f}H718" stroke="#d9d8cd" fill="none"/>',
                      f'<text x="{px(x):.2f}" y="314" text-anchor="middle">{x.normalize():f}</text>',
                      f'<text x="70" y="{py(y)+4:.2f}" text-anchor="end">{y.normalize():f}</text>'])
    coords = " ".join(f"{px(x):.2f},{py(y):.2f}" for x, y in points)
    parts.append(f'<polyline points="{coords}" fill="none" stroke="#1f5e52" stroke-width="2"/>')
    for x, y in points:
        parts.append(f'<circle cx="{px(x):.2f}" cy="{py(y):.2f}" r="3" fill="#1f5e52"/>')
    for q in result["targets"]:
        if q["status"] == "unique":
            x, y = D(q["logH_ranges"][0][0]), D(q["density"])
            parts.append(f'<circle cx="{px(x):.2f}" cy="{py(y):.2f}" r="6" fill="none" stroke="#a6471f" stroke-width="2"/>')
    xlabel = "log10 exposure (relative)" if config["scale"] == "相对 logH" else "log10(H / 1 lx s)"
    parts.append(f'<text x="398" y="345" text-anchor="middle">{xlabel}</text></g></svg>')
    return "\n".join(parts) + "\n"
