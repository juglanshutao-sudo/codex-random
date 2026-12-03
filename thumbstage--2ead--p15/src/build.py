"""Build offline artwork, digital binding data and a four-sheet A4 imposition."""
from pathlib import Path
import json
from html import escape
from binding import face, outline, point_string, TRACKS
from illustrate import image
from sampler import sampler, face_drawing

ROOT=Path(__file__).resolve().parent.parent
DESCRIPTIONS={
 'water': ['管口悬着一滴朱红的水。','水滴拉长，从管口落下。','第一股水在砖缝上摊开。','水沿旧泳道抬起一条脊。','浪头卷起，短暂离开地面。','浪峰合拢，露出一道白线。','水脊松开，沿坡奔向排水口。','最后一圈水收进铁格栅。'],
 'queue': ['三只朱鹭从池底左侧排队入场。','领头的迈开长腿，队尾紧跟。','三只鸟横过第一条泳道。','它们保持间距，绕过排水口。','队首发现远处的扶梯。','领头的收步，第二只继续。','队尾赶上，斜线缓缓转向。','三只鸟并排望着同一处出口。'],
 'moon': ['一轮朱月悬在扶梯上方。','月亮沿着梯子的轴线下落。','月亮低到刚刚擦过围栏。','月亮抵达银色扶梯顶端。','它沿梯子沉入空池。','它从梯脚滚过一条泳道。','月面倾斜，沿池底滚向格栅。','月光在排水口躺平。']}
TITLE={'water':'水脊','queue':'队列','moon':'月光','leader':'前导叶'}
SHEETS=[list(range(1+8*i,9+8*i)) for i in range(3)]+[[0]]


def label(x,y,content,size=3,extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" {extra}>{escape(content)}</text>'


def plate(n, x,y):
    track,frame=face(n)
    label_en=f'LEAF {n:02} | {track.upper()} {frame}'
    text = [f'<g transform="translate({x} {y})" data-leaf="{n}" data-track="{track}" data-frame="{frame}">',
            f'<polygon class="die" points="{point_string(n)}"/>',
            '<path class="bind" d="M5 1V59"/>']
    if n:
        text.append(f'<svg x="8" y="6.4" width="76" height="44.34" viewBox="0 0 720 420">{image(track,frame-1)}</svg>')
    else:
        text.extend([label(11,22,'第三个拇指印',8),label(11,34,'THUMBSTAGE',5),label(11,45,'前导叶  /  先翻这一张',3.4)])
    text += [label(9,56.5,label_en,2.7),label(81.8,56.5,'正面 ↑',2.5,'text-anchor="end"'),'</g>']
    return ''.join(text)


def sheet(index, numbers):
    g=[f'<svg class="sheet" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297" width="210mm" height="297mm" aria-label="纸样第 {index+1} 张">',
       label(8,10,'第三个拇指印  /  裁切纸样',4),
       label(202,10,f'A4   ·   100%   ·   {index+1} / 4',3.1,'text-anchor="end"')]
    for i,n in enumerate(numbers): g.append(plate(n,8+(i%2)*99,18+(i//2)*65))
    if index==3:
        lines=[
          (96,'装订与表演',6),(108,'1   单面打印四张 A4，选「实际大小 / 100%」，关闭页眉页脚。',3.6),
          (117,'2   用尺量页底校准线，应为 50 mm。沿每张叶片外侧实线裁下，',3.6),
          (124,'     保留实线圈住的凸台；左边虚线标出装订区。',3.6),
          (135,'3   叶 00 放最上面，依次向下叠 01–24，所有图朝上、字头向上。',3.6),
          (144,'     对齐左边与上边，夹紧左侧 5 mm；用两只小夹先试翻。',3.6),
          (155,'4   右书口握上、中或下档（距顶边 11 / 30 / 49 mm），',3.6),
          (162,'     从前向后将叶片向左翻，始终沿同一档拨页。',3.6),
          (173,'     每次带起到下一枚同高凸台为止，抬起这枚凸台；看右侧正面。',3.6),
          (180,'     举例：上档第一次抬起 00，看 01；第二次带起 01–03，看 04。',3.6),
          (196,'核对打开的右页',4.5),
          (207,'上档   水脊       01   04   07   10   13   16   19   22',3.8),
          (216,'中档   队列       02   05   08   11   14   17   20   23',3.8),
          (225,'下档   月光       03   06   09   12   15   18   21   24',3.8),
          (244,'最后一张 24 没有凸台。两个短裁区与凸台相差 8 mm。',3.5),
          (253,'纸重、摩擦与手势会影响翻页，纸样已做数字几何和印前验证。',3.5)]
        g.extend(label(9,y,t,s) for y,t,s in lines)
    g.append('<path d="M8 282v4 M8 284h50 M58 282v4" fill="none" stroke="#133a3c" stroke-width=".3"/>')
    g.extend([label(62,285,'50 mm',2.8),label(202,285,'单面 · 实线裁切 · 左侧装订',2.8,'text-anchor="end"'),'</svg>'])
    return ''.join(g)


def main():
    (ROOT/'plates').mkdir(exist_ok=True)
    sample_dir=ROOT/'sample-faces'
    sample_dir.mkdir(exist_ok=True)
    for n in range(1,7):
        graphic=face_drawing(n,label)
        (sample_dir/f'{n:02}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 94 60" fill="#252525" font-family="sans-serif">{graphic}</svg>')
    leaves=[]
    for n in range(25):
        track,frame=face(n)
        data={'number':n,'track':track,'frame':frame,'polygon':outline(n)}
        if n:
            svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 420" role="img"><title>{DESCRIPTIONS[track][frame-1]}</title>{image(track,frame-1)}</svg>'
            (ROOT/'plates'/f'{n:02}.svg').write_text(svg)
            data['description']=DESCRIPTIONS[track][frame-1]
        leaves.append(data)
    (ROOT/'leaves.js').write_text('const leaves = '+json.dumps(leaves,ensure_ascii=False,indent=1)+';\n')
    html='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>第三个拇指印 · 裁切纸样</title><style>
    *{box-sizing:border-box}body{margin:0;background:#e4e7dc;color:#173f42;font-family:system-ui,"Noto Sans CJK SC",sans-serif}
    header{padding:16px;display:flex;gap:1em;justify-content:center;flex-wrap:wrap;align-items:center}a{color:inherit}button{padding:.65em 1em;background:#173f42;color:white;border:0;font:inherit;cursor:pointer}
    .sheet{background:white;display:block;margin:0 auto 18px;max-width:100%;height:auto;fill:#173f42;font-family:"Noto Sans CJK SC",sans-serif}
    .die{stroke:#8c3850;stroke-width:.32;fill:none;stroke-linejoin:round}.bind{fill:none;stroke:#81958b;stroke-dasharray:1.2 1.4;stroke-width:.28}
    @page{size:A4 portrait;margin:0}@media print{html,body{margin:0;background:white}header{display:none}.sheet{width:210mm;height:297mm;max-width:none;margin:0;break-after:page;} .sheet:last-child{break-after:auto}}
    </style><header><a href="index.html">← 回到舞台</a><span>三张画叶，一张前导叶与装订说明</span><button onclick="print()">打印四张 A4</button></header>'''
    print_header=html.replace('<span>三张画叶','<a href="sample.html">先印一张七叶试片</a><span>三张画叶')
    (ROOT/'print.html').write_text(print_header+''.join(sheet(i,s) for i,s in enumerate(SHEETS))+'</html>')
    sample_header=html.replace(' · 裁切纸样</title>',' · 七叶试片</title>').replace('三张画叶，一张前导叶与装订说明','七叶单色原大试片').replace('打印四张 A4','打印一张 A4').replace('</header>','<a href="practice.html?mode=sample">在屏幕上核对试片</a></header>')
    sample_header=sample_header.replace('</style>','.sample{fill:#252525}.sample .die{stroke:#343434}.sample .bind{stroke:#888}</style>')
    (ROOT/'sample.html').write_text(sample_header+sampler(label)+'</html>')
if __name__=='__main__': main()
