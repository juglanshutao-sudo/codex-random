"""静态实验插图。只用 Python 标准库。"""
from pivots import period


def figure(path):
    g = 9.80665
    def xmap(x):
        return 500 + 792*x
    def ymap(t):
        return 326 - (t-1.48)*610
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="486" viewBox="0 0 960 486" role="img" aria-labelledby="title desc">
<title id="title">周期相同，哪两个孔可以测重力？</title>
<desc id="desc">一米均匀杆的周期曲线左右对称。水平线有四个交点。左内与右内孔构成镜像，左内与右外孔构成共轭对。</desc>
<style>text{font-family:"Noto Sans CJK SC","Microsoft YaHei",sans-serif;fill:#142d36}.tick{font-size:12px;fill:#52666c}.note{font-size:15px}.axis{stroke:#b1bdba;stroke-width:1}</style>
<rect width="960" height="486" fill="#f9f9f3"/>
<text x="54" y="49" font-size="30" font-weight="bold">周期相同，哪两个孔可以测重力？</text>
<text x="55" y="78" class="note">均匀杆　L = 1 m　 ·　小振幅　 ·　水平线通过四个支点</text>
<defs><clipPath id="bounds"><rect x="103" y="105" width="794" height="222"/></clipPath></defs>''']
    for t in (1.5,1.6,1.7,1.8):
        y = ymap(t)
        svg.append(f'<path d="M104 {y:.1f} H896" class="axis"/><text x="90" y="{y+4:.1f}" text-anchor="end" class="tick">{t:.1f}</text>')
    svg.append('<text x="58" y="109" class="tick">T (s)</text>')
    for i in range(-5,6):
        x = xmap(i/10)
        svg.append(f'<text x="{x:.1f}" y="348" text-anchor="middle" class="tick">{i/10:g}</text>')
    svg.append('<text x="896" y="371" text-anchor="end" class="tick">距质心的有符号位置 x (m)</text>')
    for sign in (-1,1):
        coords = [(xmap(sign*i/1000),ymap(period(1,i/1000,g))) for i in range(75,501)]
        points = ' '.join(f'{x:.2f},{y:.2f}' for x,y in coords)
        svg.append(f'<polyline points="{points}" fill="none" stroke="#00686a" stroke-width="3.6" clip-path="url(#bounds)"/>')
    y = ymap(period(1,.2,g))
    svg.append(f'<path d="M104 {y} H896" stroke="#945c31" stroke-width="1.8" stroke-dasharray="5 5"/>')
    for h,label in zip((-5/12,-.2,.2,5/12),"ABCD"):
        x = xmap(h)
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="#fff9ed" stroke="#753d18" stroke-width="2.3"/><text x="{x:.2f}" y="{y-13:.2f}" text-anchor="middle" font-size="16" font-weight="bold">{label}</text>')
    svg.append('''<path d="M55 388 H905" stroke="#aabdb6"/>
<text x="55" y="418" font-size="18" font-weight="bold">B ↔ C　镜像孔</text>
<text x="55" y="447" class="note">等距质心，孔距 0.4000 m；用它求 g 会偏低 35.14%。</text>
<text x="522" y="418" font-size="18" font-weight="bold">B ↔ D、A ↔ C　共轭孔</text>
<text x="522" y="447" class="note">分居质心两侧，一内一外；孔距 0.6167 m。</text>
</svg>''')
    path.write_text('\n'.join(svg)+'\n',encoding="utf-8")


def outcome_figure(path, result):
    """Show mutually exclusive outcomes, separately from the ambiguity flag."""
    palette = ("#086b68","#d99445","#c4c8c0")
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" width="920" height="430" viewBox="0 0 920 430" role="img" aria-labelledby="title desc">
<title id="title">改变孔距之后，有多少次可以配对？</title>
<desc id="desc">按目标水平和孔距列出完整两对、仅余一对、没有可用对的次数。公共孔使用同一计时记录。</desc>
<style>text{font-family:"Noto Sans CJK SC",sans-serif;fill:#183740}</style>
<rect width="920" height="430" fill="#f9f9f3"/>
<text x="44" y="48" font-size="29" font-weight="bold">改变孔距之后，有多少次可以配对？</text>''']
    n = result["seeds"]
    width = result["total_timer_halfwidth_ms"]
    svg.append(f'<text x="44" y="79" font-size="15">每行 {n} 次　·　公共孔共享同一次测量　·　十周期总计时误差半宽 {width:g} ms</text>')
    for i, (label, color) in enumerate(zip(("完整两对","仅余一对","无可用对"),palette)):
        x = 220 + i*170
        svg.append(f'<rect x="{x}" y="107" width="17" height="17" fill="{color}"/><text x="{x+25}" y="122" font-size="15">{label}</text>')
    for i, row in enumerate(result["conditions"]):
        y = 151+49*i+(15 if i>=2 else 0)
        offset = row["offset_m"]*1000
        svg.append(f'<text x="44" y="{y+22}" font-size="16">Δℓ {offset:g} mm</text><text x="165" y="{y+22}" font-size="16">{row["step_mm"]} mm 孔距</text>')
        complete = row["complete_two"]
        none = row["no_usable_pair"]
        x = 290
        for j, count in enumerate((complete,n-complete-none,none)):
            w = 572 * count / n
            if count:
                svg.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="31" fill="{palette[j]}"/>')
                if w >= 32:
                    ink = "#ffffff" if j == 0 else "#152c2f"
                    svg.append(f'<text x="{x+w/2:.2f}" y="{y+22}" text-anchor="middle" font-size="15" style="fill:{ink}">{count}</text>')
            x += w
    svg.append('''<path d="M44 370 H871" stroke="#adbbb5"/>
<text x="44" y="399" font-size="15">Δℓ 表示目标等效摆长超出最小值 2k 的距离。色块标出试次计数。</text></svg>''')
    path.write_text('\n'.join(svg)+'\n',encoding="utf-8")
