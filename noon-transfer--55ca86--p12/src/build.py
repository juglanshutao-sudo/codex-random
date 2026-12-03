"""Build the two self-contained offline pages from the same public records."""
import json
import math
from html import escape
from rail import ROOT, CLOCKS, load, solve

SRC = ROOT / "src"
DEMO = ROOT / "demo"
LINE = load()
CASES = LINE["cases"]


def doc(title, css, body, script=""):
    return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style><body>{body}{script}</body></html>'''


def rings(cx, cy, radius, inside):
    ticks = []
    for i in range(60):
        theta = i * math.pi / 30
        sn, cs = math.sin(theta), -math.cos(theta)
        end = radius - 1.5
        start = end - (4.4 if i % 5 == 0 else 2.2)
        ticks.append(f'<path d="M{cx+start*sn:.3f},{cy+start*cs:.3f} L{cx+end*sn:.3f},{cy+end*cs:.3f}" stroke-width="{0.55 if i%5==0 else 0.25}"/>')
        if i % 5 == 0:
            pos = radius - 8.4
            ticks.append(f'<text x="{cx+pos*sn:.3f}" y="{cy+pos*cs+1.4:.3f}" font-size="4" fill="currentColor" stroke="none" text-anchor="middle">{i:02}</text>')
    name = "地方读数 · 转盘" if inside else "铁路分钟 · 底盘"
    sub = "转到本站总偏移" if inside else "把此盘垫在下面"
    return f'<g stroke="currentColor" fill="none"><circle cx="{cx}" cy="{cy}" r="{radius}" stroke-width=".6"/>{"".join(ticks)}<circle cx="{cx}" cy="{cy}" r=".85" stroke-width=".35"/><path d="M{cx-2},{cy}h4 M{cx},{cy-2}v4" stroke-width=".3"/></g><g fill="currentColor" text-anchor="middle"><text x="{cx}" y="{cy-10}" font-size="4.8">{name}</text><text x="{cx}" y="{cy+12}" font-size="3.3">{sub}</text></g>'


def dial():
    return f'''<svg class="dial" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 166" aria-label="可剪纸钟，两圈每格一分钟">
    <g color="#183c35">{rings(53,54,51,False)}</g>
    <g color="#994124">{rings(125,122,38,True)}</g>
    <g fill="#183c35" font-size="3.5"><text x="112" y="21">校准打印比例</text><path d="M112 30h50m-50 -2v4m50 -4v4" stroke="#183c35" fill="none" stroke-width=".5"/><text x="112" y="37">两端间距 50 mm</text>
    <text x="112" y="48">装配侧视 / 纸扣穿过两层</text><path d="M115 61h51 M119 56h43" fill="none" stroke="#183c35" stroke-width="1.2"/><path d="M137 52h7 M140.5 52v12l-5 2m5-2l5 2" stroke="#994124" stroke-width=".65" fill="none"/><text x="112" y="74">上层小转盘，下层大底盘。</text>
    <text x="6" y="130">在中心十字穿入纸扣。</text><text x="6" y="137">两圈共心，字面都朝上。</text><text x="6" y="144">剪外缘实线，保留刻度。</text></g></svg>'''


def stamp(value):
    return escape(value[5:].replace("-","/"))


def stations():
    return "".join(f'<span><b>{k}</b> {s["name"]} <code>{s["lon"]:+g}°</code></span>' for k,s in LINE["stations"].items())


def almanac():
    return "，".join(f'{stamp(day)} 取 {minutes:+d} 分' for day,minutes in sorted(LINE["equation"].items()))


def clues(case):
    return "".join(f'<article class="slip"><div class="cluehead"><strong>{escape(clue["title"])}</strong><code>{stamp(clue["stamp"])}{(" ±" + str(clue["error"]) + " 分") if clue["error"] else ""}</code></div><p>{escape(clue["quote"])}</p></article>' for clue in case["clues"].values())


def table(case, leg):
    dest = "铅桥 → 枫埠" if leg=="first" else "枫埠 → 雾湾"
    rows = "".join(f'<tr><td>{escape(n)}</td><td>{stamp(dep)}</td><td>{duration} 分</td></tr>' for n,dep,duration in case[leg])
    return f'<table><caption>{dest}</caption><thead><tr><th>车次</th><th>铁路发车</th><th>历时</th></tr></thead><tbody>{rows}</tbody></table>'


def rules(case):
    return f'封件后到铅桥站台 {case["walk"]} 分钟，枫埠移箱 {case["transfer"]} 分钟。到点可登车、签收。两段须各选一车。'


def edition(case):
    return "23 IX · 1897" if case["id"]=="day" else "23—24 IX · 1897"


def pagehead(k, label):
    return f'<header class="printhead"><span>雾湾铁路 / 校时员工作簿</span><code>{k} / 04</code></header><div class="kicker">{label}</div>'


def print_case(i, case):
    count = len(case["clues"])
    labels = {"ready":"封件","deadline":"截止","gate":"发签范围"}
    lines = "".join(f'<tr><td>{labels[key]}</td><td></td><td></td><td></td></tr>' for key in case["clues"])
    chips = "".join(f'<span>{lbl}<br>日____ 时____</span>' for lbl in ["封件","首发","枫埠到","接车发","签收"])
    return f'''<section class="sheet">{pagehead(i,edition(case))}<h1>{case["title"]}</h1><p class="lead">{case["story"]}</p>
    <div class="call">{rules(case)}</div><p>先辨认每张票据的钟源，取第 3 页车表查两段车次。第 4 页钟盘可将分针换回铁路时。</p>
    {clues(case)}<h3>校时记录</h3><table class="fill"><thead><tr><th>物证</th><th>钟源</th><th>总偏移 / 分</th><th>铁路日期、时分</th></tr></thead>{lines}</table>
    <p>验票须核的原票：{"枫埠晨光日志（填写最早及最晚铁路时）" if "gate" in case["clues"] else "铅桥封匣收据（填写铁路时）"}。</p><h3>补写枫埠换乘记录</h3><p class="blank">来车 __________　到达 __________　接车 __________　发车 __________</p>
    <p class="blank">余量 __________ 分　　交付日与时分 ______________________</p>
    <h3>铁路时间条</h3><p>沿虚线裁开，填上铁路日期与时分，按先后摆放；同分钟可叠放。</p><div class="chips">{chips}</div>
    <footer>正午还没到站　/　{case["edition"]}案卷　　　　　数字验票台见 index.html</footer></section>'''


def print_book():
    cards = "".join(print_case(i,c) for i,c in enumerate(CASES,1))
    halves = []
    for case in CASES:
        halves.append(f'<div class="half"><div class="kicker">{edition(case)}</div><h2>{case["edition"]}行车簿</h2>{table(case,"first")}{table(case,"second")}</div>')
    cards += f'''<section class="sheet">{pagehead(3,"POCKET TIMETABLE")}<h1>枫埠接车簿</h1><p>1897 年 9 月，此线与车班均为原创。票据日期写的是其钟面日期，行车簿日期一律为铁路日期。沿中线对折，把本案车次放在手边。</p><div class="twocol">{"".join(halves)}</div>
    <div class="call">{LINE["anchor"]}</div><div class="stations">{stations()}</div>
    <h3>两次校正</h3><p>东经为正，西经为负。地方平时 = 铁路时 + 4 ×（本站经度 − 基准经度）分钟。地方视时 = 地方平时 + 均时差。反推铁路时依次减去相应项。</p>
    <p>教学用历表（均时差 = 视时减平时）：地方平时日期 {almanac()}。每个历日在题中使用固定整数值。口供 ±1 分包含两端。所有时刻按整分钟比较。</p>
    <footer>核验所有允许读数都可交付，方可签发稳妥接力票。</footer></section>'''
    cards += f'''<section class="sheet">{pagehead(4,"CALIBRATION INSTRUMENT")}<h1>两圈分针换算盘</h1><p>单面 A4，按原大 100% 打印。量准 50 mm 标线后再剪。外圈是铁路分钟，内圈是本地读数。备剪刀与一枚双脚纸扣。</p>{dial()}
    <h3>把两种分针对到同一瞬间</h3><p>① 算出地方钟相对铁路的总偏移。店钟只取经度差，日晷还需加当日均时差。</p>
    <p>② 以铁路 00 分为准，在它正对处摆好地方圈的偏移刻度；负值加 60。例如 −8 分，让内圈 52 正对外圈 00。</p>
    <p>③ 在内圈找到票据分钟，从外圈读取同位置的铁路分钟。另用完整日期时分减去总偏移，决定进位或退位。例：地方 11:52，偏移 −8，铁路是 12:00。</p>
    <footer>两圈的 00 始终指向同一刻度时，表示当地总偏移为零。</footer></section>'''
    return doc("正午还没到站 · 打印工作簿",(SRC/"print.css").read_text(),cards)


def select(name, prompt, options):
    choices = "".join(f'<option value="{escape(value)}">{escape(label)}</option>' for value,label in options)
    return f'<label>{prompt}<select name="{name}" required><option value="">请选择</option>{choices}</select></label>'


def audit_form(case):
    role = "gate" if "gate" in case["clues"] else "ready"
    clue = case["clues"][role]
    clock = select("clock","原票用哪种钟",list(CLOCKS.items()))
    late = ('<label>最晚铁路时<input name="last" placeholder="月/日 时:分" maxlength="11" required></label>'
            if clue["error"] else "")
    early = "最早铁路时" if clue["error"] else "铁路时"
    reading = int(clue["stamp"][-2:])
    dial_svg = (f'<svg viewBox="0 0 110 110" class="live-wheel" role="img" aria-label="外圈铁路分钟，内圈地方分钟，细线穿过票面分钟">'
        f'<g color="#183c35">{rings(55,55,51,False)}</g><g class="local-ring" color="#994124">'
        f'<circle cx="55" cy="55" r="38" fill="#f8f6ef"/>{rings(55,55,38,True)}</g>'
        '<g class="reading-ray" stroke="#70351d" stroke-width=".7"><path d="M55 4.5v4 M55 15v7"/>'
        '<path d="M53.8 6.7 L55 4.5 L56.2 6.7" fill="none"/></g></svg>')
    return f'''<section class="audit"><h3>把票据校到铁路时</h3><p>验票前先核对「{clue["title"]}」。用纸盘或下方同刻度的转盘对照原票分钟，再自行判断小时与日期。</p>
        <form class="audit-form" data-id="{case["id"]}" data-role="{role}" data-minute="{reading}">
        <div class="bench"><div>{dial_svg}<p class="wheel-note">外圈铁路 · 内圈地方<br>细线对准票面 {reading:02} 分</p></div>
        <div>{clock}<label>地方读数减铁路时 / 分<input name="offset" type="number" step="1" min="-720" max="720" placeholder="输入偏移，转动内圈" required></label></div></div>
        <div class="pair"><label>{early}<input name="firstTime" maxlength="11" placeholder="月/日 时:分" autocomplete="off" required></label>{late}</div>
        <button type="submit">核对这张原票</button><output aria-live="polite"></output></form></section>'''


def report_form(case):
    first=select("first","铅桥的来车",[(r[0],r[0]) for r in case["first"]])
    second=select("second","枫埠的接车",[(r[0],r[0]) for r in case["second"]])
    return f'''<form class="route-form" data-id="{case["id"]}"><h3>签发行车票</h3><p>填入两段车次与来车抵达枫埠的铁路日时。</p><div class="pair">{first}{second}</div>
    <label>枫埠到达 · 月/日 时:分<input name="arrival" placeholder="例　09/23 10:05" autocomplete="off" maxlength="11" required></label>
    <button type="submit">检验这份接力票　→</button><output aria-live="polite"></output><button type="button" class="save-ticket" hidden>保存验票回执</button> <button type="button" class="reset-case">重开本案</button></form>'''


def web_page():
    panels=[]
    for i,case in enumerate(CASES):
        panels.append(f'''<section class="panel" id="{case["id"]}" {("hidden" if i else "")}><div class="main"><div class="kicker">{edition(case)}　/　{case["edition"]}</div><h2>{case["title"]}</h2><p class="story">{case["story"]}</p>
        <div class="source">{LINE["anchor"]}</div><div class="stations">{stations()}</div><h3>旅客手里的票据</h3>{clues(case)}<details><summary>查阅校时法与当日历表</summary><p>东为正。地方平时比铁路多 4 ×（本站经度 − 基准经度）分钟，视时再加均时差。反算请减去总偏移。票据写其钟面日期，均时差按地方平时日期选行。{almanac()}。均为教学给定整分。当日无法匹配时应保留日期疑问。</p></details>{audit_form(case)}</div>
        <aside><div class="kicker">STATION REGISTER</div><h2>行车簿</h2><p>{rules(case)}</p>{table(case,"first")}{table(case,"second")}{report_form(case)}</aside></section>''')
    page=f'''<header><div>雾湾铁路 <em>／</em> 校时室</div><a href="workbook.pdf">下载 A4 工作簿 ↗</a></header><main><div class="hero"><div class="kicker">MERIDIAN LINE　·　1897</div><h1>正午还没到站</h1><p>三种钟，一条铁路。一盒铅字和次日的晨报纸型，等你签发接力票。</p></div><nav aria-label="选择案卷"><button data-case="day" aria-pressed="true">日班 · 铅字盒</button><button data-case="night" aria-pressed="false">夜递 · 晨报纸型</button></nav>{"".join(panels)}<footer>站名、车班、案件和整数历表为原创教学材料。历史参照与模型范围见 README。</footer></main>'''
    proofs = {c["id"]:solve(LINE,c) for c in CASES}
    script = "<script>const proofs="+json.dumps(proofs,ensure_ascii=False)+";\n"+(SRC/"play.js").read_text()+"</script>"
    return doc("正午还没到站 · 枫埠铁路校时室",(SRC/"play.css").read_text(),page,script)


if __name__ == "__main__":
    DEMO.mkdir(exist_ok=True)
    (DEMO/"workbook.html").write_text(print_book(),encoding="utf-8")
    (DEMO/"index.html").write_text(web_page(),encoding="utf-8")
