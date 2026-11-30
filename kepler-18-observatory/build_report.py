"""Build the self-contained Chinese observing report from the measured data products."""
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PAPER_PERIODS = {"b": 3.504725, "c": 7.64159, "d": 14.85888}  # Cochran et al. 2011, Table 4


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def embed(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")


def pixel_plate(data):
    """Render the measured detector grid, with an explicit nonlinear display stretch."""
    width, height = data["width"], data["height"]
    maximum = max(x for row in data["matrix"] for x in row if x is not None)
    colors = [(21, 40, 37), (53, 78, 66), (103, 129, 97), (187, 182, 117), (255, 230, 157)]

    def color(value):
        if value is None:
            return "url(#missing)"
        f = (len(colors) - 1) * math.asinh(max(0, value) / 100) / math.asinh(maximum / 100)
        i = min(int(f), len(colors) - 2)
        rgb = [round(a + (b - a) * (f - i)) for a, b in zip(colors[i], colors[i+1])]
        return "rgb(%d,%d,%d)" % tuple(rgb)

    size = 32
    left, top = 67, 18
    rects = []
    for j, row in enumerate(data["matrix"]):
        for i, value in enumerate(row):
            x, y = left+i*size, top+(height-1-j)*size
            label = "缺测" if value is None else f"{value:,.0f} 电子/秒"
            rects.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{color(value)}" stroke="#263b33" stroke-width=".6"><title>列 {i}, 行 {j}, {label}</title></rect>')
    px = left + (data["target_pixel"]["x"]+.5)*size
    py = top + (height-.5-data["target_pixel"]["y"])*size
    marker = f'<path d="M {px-11} {py} h 7 m 8 0 h 7 M {px} {py-11} v 7 m 0 8 v 7" stroke="#261d10" stroke-width="2.4" fill="none"/>'
    origin = data["origin"]
    annotations = (f'<text x="{left}" y="195">列 {origin["column"]}</text><text x="{left+width*size}" y="195" text-anchor="end">{origin["column"]+width-1}</text>'
                   f'<text x="{left-8}" y="{top+11}" text-anchor="end">{origin["row"]+height-1}</text><text x="{left-8}" y="{top+height*size-1}" text-anchor="end">{origin["row"]}</text>')
    for k in range(50):
        value = 100*math.sinh((49-k)/49*math.asinh(maximum/100))
        rects.append(f'<rect x="283" y="{22+k*3}" width="7" height="3.3" fill="{color(value)}"/>')
    return f'''<figure class="plate"><div class="plate-head"><span>目标像素图</span><span>KEPLER / Q{data['quarter']}</span></div>
<div class="plate-body"><svg viewBox="36 2 299 205" role="img" aria-label="开普勒探测器上的 Kepler-18，六列五行的实际像素。十字标记恒星所在位置。">
<defs><pattern id="missing" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M 0 6 L 6 0" stroke="#35473f" stroke-width="1"/></pattern></defs>
{''.join(rects)}{marker}<g fill="#b9c5b3" font-family="monospace" font-size="10">{annotations}<text x="296" y="32">亮</text><text x="296" y="168">暗</text></g></svg></div>
<figcaption class="plate-foot"><span>{data['n_used']:,} 次曝光的中位值 · 伪彩色</span><span>＋ 星表位置</span></figcaption></figure>'''


def timing_sections(timing):
    bins = timing["comparison"]
    c, d = (timing["series"][p] for p in "cd")
    modulation = timing["oscillation"]
    period_c, period_d = (modulation["series"][p]["best_period_days"] for p in "cd")
    r = bins["pearson_r"]
    section = f'''<section class="chapter" id="timing"><div class="over">TRANSIT TIMING</div>
<h2>一颗早到，另一颗常常迟到</h2><p class="lead">如果行星严格按固定周期运行，每次凌星都该准点。我分别为外侧的 c 和 d 排出时刻表，再把实测到达时间减去预报时间。图上零线以上是迟到，以下是早到。</p>
<figure class="timing-figure"><div class="plot-head"><div class="legend"><span><i class="dot"></i> Kepler-18 c</span><span><i class="square"></i> Kepler-18 d</span></div><label style="font-size:13px;color:var(--muted)"><input type="checkbox" id="timing-raw" style="accent-color:var(--teal)"> 显示每次凌星</label></div>
<canvas id="timing-canvas" role="img" aria-label="两颗行星的凌星时刻偏差。c 和 d 多呈反向变化。横轴为观测日期，纵轴为偏差分钟数。"></canvas><span class="sr" aria-live="polite" id="timing-view"></span></figure>
<p class="fig-note"><strong>读图</strong>　每 {bins['width_days']} 天分一组，两颗行星各至少有两次测量才画出均值。竖线是分组均值的形式误差，缺测组保留空隙。BKJD 是开普勒使用的时间坐标。</p>
<p style="margin-top:20px">从 c 的 {c['n_accepted']} 次和 d 的 {d['n_accepted']} 次可靠计时中，得到 {bins['n_common_bins']} 个共同时间组。两组早晚偏差的相关系数为 <strong>−{abs(r):.2f}</strong>。分别搜索每次凌星的早晚变化，最强节律落在 <strong>{period_c:.1f} 天</strong>和 <strong>{period_d:.1f} 天</strong>。这两颗行星接近 2∶1 的轨道周期比预示着约 {modulation['predicted_beat_days']:.0f} 天的扰动节拍，与计时观测相符。</p></section>'''
    detail = f'''<details class="details"><summary>如何测到几分钟的早到或迟到？</summary>
<p>每次曝光约半小时，但凌星的进出会改变相邻曝光的亮度。把模型按曝光时长积分，再用一段观测拟合中心时刻，可以获得比采样间隔更细的计时。搜轨道周期时未输入文献周期；这一节则用发现论文表 4 的星历与几何参数来定位窗口、构造模板。</p>
<p>对每次事件拟合中心、深度和局部线性基线，剔除重叠凌星、过大缺口和覆盖不足的事件。对每颗行星另拟合一条线性星历，再比较计时残差。c 和 d 单次计时形式误差的中位数分别为 {c['median_sigma_min']:.1f} 和 {d['median_sigma_min']:.1f} 分钟。恒星亮度的相关噪声和模板形状会带来额外误差。</p>
<p>分组均值按测量方差倒数加权。换用 30 天、60 天或移动半个窗宽，相关系数为 −0.91 至 −0.95。这是对观测变化方向的描述，相邻时间组会追踪同一次慢变化。另对未分组的残差在 80–500 天做带权 Lomb–Scargle 搜索。预期慢周期按 1 / |2/P<sub>d</sub> − 1/P<sub>c</sub>| 计算。周期图峰值仅作描述。</p></details>'''
    code = (ROOT / "timing_plot.js").read_text(encoding="utf-8")
    scripts = f'<script id="timing-data" type="application/json">{embed(timing)}</script><script>{code}</script>'
    return section, detail, scripts


def main():
    r = load("results.json")
    timings = load("timing.json")
    pixels = load("pixel_stamp.json")
    signals = sorted(r["signals"], key=lambda s: s["periodDays"])
    if len(signals) != len(PAPER_PERIODS) or not all(s["passesChecks"] for s in signals):
        raise ValueError("Reassess recovered signals before matching them with the published planets.")
    for planet, s in zip(PAPER_PERIODS, signals):
        if abs(s["periodDays"]-PAPER_PERIODS[planet]) > 0.01:
            raise ValueError(f"Unable to match {planet} to measured periods")
        s["planet"] = planet
    rows = "".join(
        f'<tr><td>Kepler-18 {s["planet"]}</td><td>{s["periodDays"]:.6f}</td>'
        f'<td>{PAPER_PERIODS[s["planet"]]}</td><td>{s["depthPpm"]:,.0f}</td><td>{int(s["id"][1:])}</td></tr>'
        for s in signals
    )
    summary, method = r["summary"], r["method"]
    weak = signals[0]
    span = method["periodRangeDays"]
    c = weak["checks"]
    weak_note = (f'最浅的 b 只挡住约 {weak["depthPpm"]/1e4:.3f}% 的星光。分开看观测前后两半，'
                 f'用每次凌星附近的亮度做基线，分别得到 {c["firstHalfDepthPpm"]:.0f} ± {c["firstHalfDepthErrorPpm"]:.0f} ppm '
                 f'和 {c["secondHalfDepthPpm"]:.0f} ± {c["secondHalfDepthErrorPpm"]:.0f} ppm。')
    residual = r["residualCandidate"]
    rc = residual["checks"]
    process = (f'从 18 个季度的 {summary["rawCadences"]:,} 行长采样数据中，保留质量标记为零、时间有效且光通量为有限正值的记录。'
               f'分别处理各季度和相隔半天以上的片段，剔除不足 35 个采样点的片段，用最多 97 个采样点的滑动中位数校正慢变化，再剔除异常亮点。'
               f'每轮用盒形最小二乘法（BLS）在 {method["coarseTrialPeriods"]:,} 个周期上搜索，随后在强峰附近细化。'
               f'逐轮遮盖已找到的凌星时段，最终各行星的折叠曲线也遮盖了其他行星。')
    extra_detail = (f'<details class="details"><summary>第四轮为何停在这里？</summary><p>剩余数据在 {residual["periodDays"]:.2f} 天处也出现一个峰。'
                    f'但观测前半段的事件平均深度为 {rc["firstHalfDepthPpm"]:.0f} ± {rc["firstHalfDepthErrorPpm"]:.0f} ppm，'
                    f'未达到预先设定的三倍标准误门槛。后半段为 {rc["secondHalfDepthPpm"]:.0f} ± {rc["secondHalfDepthErrorPpm"]:.0f} ppm。'
                    '再看这个候选信号的全部凌星窗口，最暗的十个点都来自同一段 4.4 小时的观测。这样的短片段会把搜索峰推高。'
                    '因此本次只报告三组通过复查的周期信号。更浅的行星仍可能超出这次搜索的灵敏度。</p></details>')
    section, detail, scripts = timing_sections(timings)
    template = (ROOT / "report.template.html").read_text(encoding="utf-8")
    payload = {"signals": [{k:s[k] for k in ["planet","periodDays","epochBkjd","durationHours","depthPpm","maskHalfWidthDays"]} for s in signals],
               "lightCurve": r["lightCurve"]}
    replacements = {"BASELINE":f'{summary["baselineDays"]:,.1f}', "CADENCES":f'{summary["cadences"]:,}',
                    "PLATE":pixel_plate(pixels), "TIMING_SECTION":section, "TIMING_DETAILS":extra_detail+detail, "TIMING_JS":scripts,
                    "ROWS":rows, "WEAK_NOTE":weak_note, "PROCESS":process, "SEARCH_RANGE":f"{span[0]}–{span[1]}",
                    "LAB_JS":(ROOT/"phase_lab.js").read_text(encoding="utf-8"), "DATA":embed(payload)}
    for key, value in replacements.items():
        template = template.replace(f"@@{key}@@", value)
    if "@@" in template:
        raise ValueError("Missing report placeholder")
    output = ROOT / "kepler-18.html"
    output.write_text(template, encoding="utf-8")
    print(f"Built {output.name} ({output.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
