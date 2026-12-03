"""Portable A4 action score. Open as HTML or print directly to PDF."""
from pathlib import Path

STYLES = """
@page{size:A4 portrait;margin:15mm}
*{box-sizing:border-box}
body{color:#182f32;margin:auto;width:min(180mm,100%);font:13px "Noto Sans CJK SC",sans-serif}
article{break-after:page}article:last-of-type{break-after:auto}h1{font: bold 34px "Noto Serif CJK SC",serif;margin:4mm 0 1mm}
.head{border-top:3px solid #263d3d;padding-top:2mm;font-weight:700}.notes{line-height:1.65;margin:2mm 0}
table{border-collapse:collapse;width:100%;table-layout:fixed;margin-bottom:2mm}
th,td{border-bottom:1px solid #c2c5b9;text-align:center;padding:1.4mm 0}
thead th{font-size:10px;color:#506266}th:first-child{width:16%;text-align:left}
td{font: bold 15px "Noto Sans CJK SC",sans-serif}.press{color:#a43f23}.lift,.hold{color:#536c70}.bar{font-weight:700;border-top:1px solid #506266;padding-top:1mm}
footer{border-top:1px solid #263d3d;padding-top:2mm;font-size:10px}
@media screen{body{padding:12px}article{padding-bottom:30px}}
"""


def make(events, path):
    from render import NAMES, CUES, TONES
    slot = {(e["tick"],e["hand"]):e for e in events}
    held = {}
    html = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>六码头换班 · 双手动作谱</title><style>'+STYLES+'</style><main>']
    for m, name in enumerate(NAMES):
        html.append(f'<article><div class="head">六码头换班　 /　双手动作谱　 ·　{m+1} / 3</div><h1>{name}</h1><p>{CUES[m]}</p>')
        html.append('<p class="notes">4/4　♩ = 75　每格半拍（0.4 秒）。双行同列同时行动。<br>① D3　② A3　③ C4　④ E4　⑤ G4　⑥ D5<br>敲＝轻弹后离开　压＝指腹触舌　持＝继续按住　释＝抬指　·＝空手<br>重／轻为力度指示，其余中强。音舌自由延响至衰减或受压。</p>')
        for b in range(m*6, (m+1)*6):
            html.append(f'<div class="bar">第 {b+1:02} 小节　 /　{b*3.2:.1f} s</div><table><thead><tr><th>拍位</th>'+''.join(f'<th>{v}</th>' for v in ['1','1½','2','2½','3','3½','4','4½'])+'</tr></thead><tbody>')
            for hand in 'LR':
                html.append('<tr><th>'+('左手' if hand=='L' else '右手')+'</th>')
                for i in range(8):
                    e = slot.get((b*8+i,hand))
                    if e:
                        a,t = e["action"],e["tongue"]
                        label = {"hit":"敲","lift":"释","press":"压"}[a]
                        if a=='hit':
                            label = {.46:'轻',.73:'敲',.96:'重'}[e["velocity"]]
                        if a=='press': held[hand]=t
                        if a=='lift': held.pop(hand)
                        label += str(t)
                    elif hand in held:
                        a,label = 'hold','持'+str(held[hand])
                    else:
                        a,label='free','·'
                    html.append(f'<td class="{a}">{label}</td>')
                html.append('</tr>')
            html.append('</tbody></table>')
        html.append('<footer>SIX BERTHS　/　六音钢舌鼓独奏　 ·　音乐与动作谱原创　 ·　编号为本曲音舌位置索引</footer></article>')
    Path(path).write_text(''.join(html)+'</main></html>')
