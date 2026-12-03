"""Render the two physical experiments as a portable, labeled vector figure."""
from html import escape


def draw(path, rows, ratio, summaries):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="655" viewBox="0 0 1080 655" role="img" aria-labelledby="title desc">',
           '<title id="title">端点出流与数值退水</title><desc id="desc">同一步长的整步脉冲与固定暴雨。横轴时间，纵轴末端出流。圆点标出计算时刻，折线连接离散端点。</desc>',
           '<rect width="1080" height="655" fill="#faf9f4"/>',
           '<g font-family="sans-serif" fill="#192d33">']
    def label(x, y, value, size=15, anchor="start", color="#233a40"):
        svg.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{escape(str(value))}</text>')
    def line(x1, y1, x2, y2, color, width=1, dash=""):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}"{style}/>')
    label(38, 49, f"数值水库何时出现负出流？   Δt/R = {ratio}" if len(ratio) < 22 else "数值水库何时出现负出流？   Δt/R ≈ 见 CSV 精确比值", 30)
    label(39, 80, "圆点标出步末瞬时出流，菱形标出原始入流的解析峰值。负出流来自数值计算。", 17)
    series = [("exact_event", "原始入流解析解", "#955b10", "3 6"),
              ("exact_grid", "分箱入流解析解", "#00756c", "8 4"),
              ("trapezoid", "梯形差分", "#a33759", "")]
    for i, (_, title, color, dash) in enumerate(series):
        xx = 43 + i * 247
        line(xx, 111, xx + 40, 111, color, 3, dash)
        label(xx + 50, 117, title)
    for top, case, heading in [(140, "pulse", "整步单位脉冲"), (392, "storm", "固定物理历时暴雨")]:
        selected = [r for r in rows if r["case"] == case and r["ratio"] == ratio]
        horizon = max(r["end_h"] for r in selected)
        summary = next(s for s in summaries if s["case"] == case and s["ratio"] == ratio)
        peak = summary["event_peak_m3_h"]
        maximum = max(max(r["q_end"] for r in selected), peak, 0.01)
        minimum = min(min(r["q_end"] for r in selected), 0)
        padding = (maximum - minimum) * .09
        ymin, ymax = minimum - padding, maximum + padding
        left, right, high, low = 91, 1032, top + 40, top + 198
        def x(t):
            return left + (right - left) * t / horizon
        def y(q):
            return low - (low - high) * (q - ymin) / (ymax - ymin)
        label(41, top + 15, heading, 20)
        label(230, top + 15, "Q [m³/h]", 14)
        for q in sorted(set([minimum, 0.0, maximum / 2, maximum])):
            line(left, y(q), right, y(q), "#97a6a7" if q == 0 else "#d9dfdc")
            label(left - 8, y(q) + 5, f"{q:.3g}", 13, "end")
        for n in range(5):
            t = horizon * n / 4
            line(x(t), high, x(t), low, "#e2e6e2")
            label(x(t), low + 21, f"{t:.3g}", 13, "middle")
        label(right, low + 40, "t [h]", 13, "end")
        for method, _, color, dash in series:
            data = [r for r in selected if r["method"] == method]
            pts = [(x(0), y(0))] + [(x(r["end_h"]), y(r["q_end"])) for r in data]
            coords = " ".join(f"{a:.2f},{b:.2f}" for a, b in pts)
            style = f' stroke-dasharray="{dash}"' if dash else ""
            svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.4"{style}/>')
            if len(pts) < 50:
                for a, b in pts:
                    radius = 4.8 if method == "exact_event" else 2.7
                    svg.append(f'<circle cx="{a:.2f}" cy="{b:.2f}" r="{radius}" stroke="{color}" fill="#faf9f4" stroke-width="1.6"/>')
        px, py = x(summary["event_peak_time_h"]), y(peak)
        points = f"{px:.2f},{py-6:.2f} {px+6:.2f},{py:.2f} {px:.2f},{py+6:.2f} {px-6:.2f},{py:.2f}"
        svg.append(f'<polygon points="{points}" fill="#ffc765" stroke="#6f480d" stroke-width="1.6"/>')
        if case == "storm":
            peak_label = f"解析峰 {peak:.4g}，采样峰 {summary['sampled_peak_m3_h']:.4g} m³/h"
            label(1010, top + 16, peak_label, 14, "end", "#85530c")
    svg.extend(["</g>", "</svg>"])
    path.write_text("\n".join(svg) + "\n", encoding="utf-8")
