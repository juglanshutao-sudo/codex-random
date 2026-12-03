"""SVG map of the visibility change for one fixed viewpoint."""
from itertools import groupby
from xml.etree.ElementTree import Element, SubElement, tostring


def render(field):
    rows, counts = field['rows'], field['counts']
    cols, nrows = len(rows[0]), len(rows)
    tile = max(12, min(58, 480 // cols, 360 // nrows))
    gx, gy = 63, 164
    split = max(567, gx + cols * tile + 38)
    width = split + 373
    legend_y = max(gy + nrows * tile + 38, 526)
    height = legend_y + 66
    root = Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(width), height=str(height),
                   viewBox=f'0 0 {width} {height}', role='img')
    root.set('aria-labelledby', 'title desc')
    SubElement(root, 'title', id='title').text = '开闭方格视野差异'
    scale = counts['open_only']
    origin = tuple(field['origin'])
    SubElement(root,'desc', id='desc').text = (f'观察格 {origin}，{scale} 个地板格仅在开方格规则下可见。'
        f"两规则均可见 {counts['both_visible']} 格，均受阻 {counts['both_blocked']} 格。差异格以菱形标记。")
    canvas = SubElement(root, 'g', {'font-family':'Noto Sans CJK SC, DejaVu Sans, sans-serif'})

    def element(tag, **attrs):
        return SubElement(canvas, tag, {key.replace('_','-'):str(value) for key, value in attrs.items()})

    def text(x, y, content, size=15, color='#172d31', **attrs):
        element('text', x=x, y=y, font_size=size, fill=color, **attrs).text = str(content)

    def rect(x, y, w, h, color):
        element('rect', x=x, y=y, width=w, height=h, fill=color)

    def diamond(x, y, r):
        element('path', d=f'M {x} {y-r} l {r} {r} l {-r} {r} l {-r} {-r} Z', fill='#ac4125')

    paper, ink, sea, dim = '#fcfaf3', '#172d31', '#08665a', '#435c5c'
    fills = {'#':'#294349', '+':'#b6dfc9', '.':'#e6e4d9', '!':'#f4d2b3'}
    rect(0,0,width,height,paper)
    rect(0,0,width,7,sea)
    text(40,50,'CORNER SIGHT',17,sea,font_weight='bold',letter_spacing='2.5')
    text(38,103,'开闭规则的视野差异',39,ink,font_weight='bold')
    text(width-40,61,f'观察格  {origin}',18,ink,text_anchor='end',font_weight='bold')
    text(width-40,91,f'{cols} × {nrows} 格   /   同一观察点',15,dim,text_anchor='end')
    rect(40,122,width-80,1,'#bdc9bf')
    for x in range(0,cols,1 if tile >= 28 else 5):
        text(gx+(x+.5)*tile, gy-11, x,13,dim,text_anchor='middle')
    for y, row in enumerate(rows):
        if tile >= 28 or y % 5 == 0:
            text(gx-12,gy+(y+.5)*tile+4,y,13,dim,text_anchor='end')
        x = 0
        for kind, group in groupby(row):
            count = sum(1 for _ in group)
            rect(gx+x*tile,gy+y*tile,count*tile,tile,fills[kind])
            x += count
    for x in range(1,cols):
        rect(gx+x*tile-.5,gy,1,nrows*tile,paper)
    for y in range(1,nrows):
        rect(gx,gy+y*tile-.5,cols*tile,1,paper)
    sample = field['differences'][:6]
    for i, item in enumerate(field['differences']):
        x,y = item['target']
        cx,cy = gx+(x+.5)*tile, gy+(y+.5)*tile
        diamond(cx,cy,min(tile*.33,17))
        if tile >= 28 and i < len(sample):
            text(cx,cy+5,i+1,14,paper,text_anchor='middle',font_weight='bold')
    ox,oy = origin
    element('circle',cx=gx+(ox+.5)*tile,cy=gy+(oy+.5)*tile,r=min(tile*.32,9),
            fill=sea,stroke=paper,stroke_width=2)

    rx = split+27
    rect(split,147,1,legend_y-164,'#bdc9bf')
    text(rx,194,f'{scale} 格',43,'#a53a20' if scale else sea,font_weight='bold')
    text(rx,225,'由可见变为受阻',21,ink,font_weight='bold')
    text(rx,251,'从擦角通行切换至擦角受阻',15,dim)
    text(rx,290,'两者均可见',14,dim)
    text(rx+113,290,counts['both_visible'],20,ink,font_weight='bold')
    text(rx+163,290,'均受阻',14,dim)
    text(rx+241,290,counts['both_blocked'],20,ink,font_weight='bold')
    rect(rx,309,width-rx-40,1,'#bdc9bf')
    if sample:
        text(rx,338,'目标格',14,dim)
        text(rx+108,338,'闭方格首挡',14,dim)
        text(rx+185,338,'同刻墙格',14,dim)
        for i, item in enumerate(sample):
            py=367+25*i
            hit=item['closed_first']
            text(rx,py,f'{i+1}.  {tuple(item["target"])}',15,ink)
            text(rx+108,py,hit['t'],15,ink)
            text(rx+185,py,'  '.join(f'({x},{y})' for x,y in hit['cells']),14,ink)
        if scale > len(sample):
            text(rx,512,f'这里列出前 {len(sample)} 项，JSON 含全部坐标。',13,dim)
    else:
        text(rx,346,'全部目标在两种规则下判定一致。',16,ink)
    rect(40,legend_y,width-80,1,'#bdc9bf')
    ly=legend_y+29
    for x,fill,label in [(43,fills['+'],'均可见'),(141,fills['.'],'均受阻'),(240,fills['#'],'墙')]:
        rect(x,ly-10,15,15,fill)
        text(x+22,ly+3,label,14,ink)
    diamond(324,ly-3,8)
    text(342,ly+3,'仅开方格可见',14,ink)
    element('circle', cx=483, cy=ly-3, r=7, fill=sea)
    text(498,ly+3,'观察格',14,ink)
    return tostring(root, encoding='unicode') + '\n'
