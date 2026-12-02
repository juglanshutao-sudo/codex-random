"""Paginate a static exposure proof; the document travels with the rendered take."""
from fractions import Fraction
from html import escape
from PIL import Image

CSS = """
@page { size:A4 landscape; margin:9mm 11mm }
*{box-sizing:border-box}
body{margin:0;background:#dee3df;color:#1e3538;font:14px/1.4 system-ui,"Noto Sans CJK SC",sans-serif}
.page{background:#fffef9;margin:24px auto;padding:24px 34px;width:1060px;break-after:page}
.page:last-child{break-after:auto}
header,footer,.title,.legend{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
header{border-bottom:2px solid #284547;padding-bottom:7px;font-size:12px;letter-spacing:.08em}
header strong{color:#9b471e}
h1{font:normal 32px/1.15 Georgia,"Noto Serif CJK SC",serif;margin:14px 0 6px}
.title p{margin:0;color:#4b6062}
.legend{justify-content:flex-start;align-items:center;margin:4px 0 10px;font-size:12px;color:#506467}
table{border-collapse:collapse;width:100%;table-layout:fixed}
th{text-align:left;font-size:12px;font-weight:600;background:#e7eeea;color:#38504f}
th,td{padding:4px 8px;border-bottom:1px solid #afbdba;overflow-wrap:anywhere}
tbody tr:nth-child(even){background:#f5f7f4}
td{height:63px}
.num{display:block;font:600 17px/1.3 ui-monospace,monospace}
time{font:12px ui-monospace,monospace;color:#4b6365;white-space:nowrap}
.img{max-width:100%;height:50px;display:block;object-fit:contain;object-position:left}
.grid{background-color:#eaeceb;background-image:conic-gradient(#d0d6d3 25%,transparent 0 50%,#d0d6d3 0 75%,transparent 0);background-size:8px 8px}
.cell{display:flex;align-items:center;gap:6px}
.cel{width:48px;height:33px;max-width:40%;object-fit:contain;border:1px solid #c6cfca}
.expose .grid{background-color:#5b6769;background-image:conic-gradient(#758280 25%,transparent 0 50%,#758280 0 75%,transparent 0)}
.cell b,.cell small{display:block}.cell b{font-size:12px}.cell small{font-size:10px;color:#5a6767}
.expose b{color:#963f1b}.hold b,.clear b{color:#536562}
.note{white-space:pre-wrap;font-size:11px}
footer{border-top:2px solid #284547;margin-top:10px;padding-top:5px;font-size:11px;color:#4b6263}
@media print{body{background:white;font-size:11px}.page{background:white;width:auto;margin:0;padding:0}tr{break-inside:avoid}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
"""


def timecode(index, fps):
    seconds, tick = divmod(index, fps)
    minute, sec = divmod(seconds, 60)
    return f'{minute:02d}:{sec:02d}+{tick:02d}'


def write_proof(shot, dest):
    assets = dest/'proof-cels'
    assets.mkdir()
    cel_src = {}
    for i,(name,im) in enumerate(shot.cels.items(),1):
        bounds = im.getchannel('A').getbbox()
        thumb = im.crop(bounds) if bounds else Image.new('RGBA',(1,1))
        thumb.thumbnail((128,76), Image.Resampling.LANCZOS)
        path = assets/f'{i}.png'
        thumb.save(path)
        cel_src[name] = f'proof-cels/{i}.png'

    nframes = len(shot.rows)
    groups = (len(shot.layers)+3)//4
    pages = ((nframes+7)//8)*groups
    with (dest/'proof.html').open('w',encoding='utf8') as doc:
        doc.write('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'
                  + escape(shot.title) + ' · 逐格校样</title><style>'+CSS+'</style><body>')
        page = 0
        for start in range(0,nframes,8):
            end = min(start+8,nframes)
            for left in range(0,len(shot.layers),4):
                right = min(left+4,len(shot.layers))
                page += 1
                doc.write(f'<section class="page"><header><strong>逐格曝光单 · 摄影校样</strong>'
                          f'<span>格 {start+1:03d}—{end:03d}　层 {left+1}—{right} / {len(shot.layers)}</span></header>'
                          f'<div class="title"><h1>{escape(shot.title)}</h1><p>{nframes} 格　·　{shot.fps} fps　·　'
                          f'{Fraction(nframes,shot.fps)} 秒</p></div>'
                          '<p class="legend">换画显示墨迹缩略图　·　保持列出继承画号　·　清空显示透明底格</p>'
                          '<table><colgroup><col style="width:10%"><col style="width:12%">')
                doc.write('<col>'*(right-left) + '<col style="width:14%"></colgroup><thead><tr>'
                          '<th>格 / 时码</th><th>合成画面</th>')
                for name in shot.layers[left:right]:
                    doc.write(f'<th>{escape(name)}</th>')
                doc.write('<th>拍摄备注</th></tr></thead><tbody>')
                for i in range(start,end):
                    state,note = shot.rows[i]
                    doc.write(f'<tr data-frame="{i+1}"><td><span class="num">{i+1:03d}</span>'
                              f'<time>{timecode(i,shot.fps)}</time></td><td>'
                              f'<img class="img grid" alt="合成第 {i+1} 格" src="frames/{i+1:05}.png"></td>')
                    for k in range(left,right):
                        action = shot.actions[i][k]
                        name = state[k]
                        if action == '.':
                            status, label = 'hold', '保持 ·'
                            icon = ''
                        elif action == '-':
                            status, label = 'clear', '清空 −'
                            icon = '<span class="cel grid"></span>'
                        else:
                            status, label = 'expose', '换画'
                            icon = f'<img alt="画稿墨迹" class="cel grid" src="{cel_src[name]}">'
                        drawing = escape(name) if name is not None else '透明'
                        doc.write(f'<td class="{status}"><div class="cell">{icon}<span><b>{drawing}</b>'
                                  f'<small>{label}</small></span></div></td>')
                    doc.write(f'<td class="note">{escape(note)}</td></tr>')
                doc.write('</tbody></table><footer><span>时码为 分:秒+格，自零起算　·　层序从底至顶</span>'
                          f'<span>{page:02d} / {pages:02d}</span></footer></section>')
        doc.write('</body></html>')
