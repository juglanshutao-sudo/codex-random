"""Typeset the full-scale placement plate, bill of materials and cut maps as vector PDF."""
import math
import re
from pathlib import Path
import fitz
from model import FAMILY, ORIGIN, STATUS

MM = 72 / 25.4
INK, MUTED, LINE, GREEN = '#193C3A', '#506B67', '#B8C9C1', '#236A5E'
PAPER, TINT = '#FBF9EF', '#EFF1E6'
CN = fitz.Font('cjk')
ROMAN = fitz.Font('tiro')
SANS = fitz.Font('hebo')
FONTS = {'cn':CN,'roman':ROMAN,'sans':SANS}
UNIT = {'unopened':'整条未启用','none':'用尽','reusable':'可复用','scrap':'碎余'}


def rgb(h):
    return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))


def mix(h,c,ratio):
    return '#'+''.join(f'{round(a*(1-ratio)*255+b*ratio*255):02x}' for a,b in zip(rgb(h),rgb(c)))


class Sheet:
    def __init__(self, doc):
        self.page=doc.new_page(width=210*MM,height=297*MM)
        self.page.insert_font(fontname='kitcn',fontbuffer=CN.buffer)
        self.rect(0,0,210,297,PAPER)

    def text(self,x,y,msg,pt=10,color=INK,font='cn',width=None):
        msg=str(msg)
        if width:
            measured=FONTS[font].text_length(msg,fontsize=pt)
            if measured>width*MM:
                pt*=width*MM/measured
        self.page.insert_text((x*MM,y*MM),msg,fontsize=pt,
                              fontname={'cn':'kitcn','roman':'tiro','sans':'hebo'}[font],color=rgb(color))

    def line(self,x1,y1,x2,y2,color=LINE,weight=.25):
        self.page.draw_line((x1*MM,y1*MM),(x2*MM,y2*MM),color=rgb(color),width=weight*MM)

    def rect(self,x,y,w,h,fill=None,stroke=None,weight=.25):
        self.page.draw_rect(fitz.Rect(x*MM,y*MM,(x+w)*MM,(y+h)*MM),
                            color=rgb(stroke) if stroke else None,
                            fill=rgb(fill) if fill else None,width=weight*MM)

    def poly(self,points,stroke,fill=None,weight=.3,closed=False):
        self.page.draw_polyline([(x*MM,y*MM) for x,y in points],color=rgb(stroke),
                                fill=rgb(fill) if fill else None,closePath=closed,width=weight*MM,
                                lineJoin=1,lineCap=1)

    def header(self,section,english,title,sub):
        self.text(16,15,'CURL ALLOWANCE',10,GREEN,'sans')
        self.text(153,15,'PAPER QUILLING  /  '+section,8,MUTED,'sans',41)
        self.line(16,19,194,19,GREEN,.5)
        self.text(16,34,title,25,INK,'cn',119)
        self.text(139,33,english,13,GREEN,'roman',55)
        self.text(16,43,sub,9,MUTED,'cn',178)

    def footer(self,score,num):
        self.line(16,278,194,278,GREEN,.3)
        self.text(16,285,score['title']+'  /  '+origins(score),8,MUTED,'cn',144)
        self.text(174,285,f'FIELD  /  {num:02d}',8,GREEN,'sans',20)


def origins(s):
    vals={b["measurement"]["origin"] for b in s["batches"]}
    vals.update(c["origin"] for b in s["batches"] for c in b["calibration"].values())
    return ' · '.join(ORIGIN[k] for k in ('simulated','measured','assumed') if k in vals)


def curve_points(path,n=34):
    for i in range(n+1):
        t=i/n; u=1-t
        yield tuple(u**3*path[j]+3*u*u*t*path[j+2]+3*u*t*t*path[j+4]+t**3*path[j+6] for j in (0,1))


def draw_piece(sh,p,color,x0,y0,scale=1,labels=True):
    a=math.radians(p['angle'])
    def point(theta,r):
        x,y=math.cos(theta),math.sin(theta)
        if p['shape']=='marquise':
            y*=.95-.55*abs(x)
        elif p['shape']=='teardrop':
            y*=(1-.70*x)/1.10
        x*=p['w']*.5*r; y*=p['h']*.5*r
        return (x0+scale*(p['x']+x*math.cos(a)-y*math.sin(a)),
                y0+scale*(p['y']+x*math.sin(a)+y*math.cos(a)))
    if p['shape']!='scroll':
        ring=[point(2*math.pi*i/64,1) for i in range(65)]
        sh.poly(ring,color,mix(color,PAPER,.86),max(.25,.50*scale),True)
    turns=4.4 if p['shape']=='tight' else 2.25 if p['shape']=='scroll' else 2.8
    spiral=[point(2*math.pi*turns*i/150,.07+.90*i/150) for i in range(151)]
    sh.poly(spiral,color,weight=max(.20,.42*scale))
    if labels:
        lx=p['x']+p['label_dx']; ly=p['y']+p['label_dy']
        dx,dy=p['label_dx'],p['label_dy']
        distance=math.hypot(dx,dy)
        if distance>max(p['w'],p['h'])/2+8:
            gap=max(p['w'],p['h'])/2+1
            sh.line(x0+scale*(p['x']+gap*dx/distance),y0+scale*(p['y']+gap*dy/distance),
                    x0+scale*(lx-2.8*dx/distance),y0+scale*(ly-2.8*dy/distance),MUTED,.15)
        sh.text(x0+scale*lx-1.7,y0+scale*ly+1,p['id'],7.4,INK,'sans',12)


def art(sh,s,x0,y0,scale=1,labels=True):
    for path in s['stems']:
        sh.poly([(x0+x*scale,y0+y*scale) for x,y in curve_points(path)],'#82978A',weight=max(.2,.45*scale))
    colors={b['id']:b['color'] for b in s['batches']}
    for p in s['parts']:
        draw_piece(sh,p,colors[p['batch']],x0,y0,scale,labels)


def plate(doc,s,plan):
    sh=Sheet(doc)
    sh.header('01','Placement plate',s['title'],'定位底图   /   以成形轮廓对位，部件号对应材料表。')
    sh.rect(16,51,178,162,'#F7F6E9',LINE,.28)
    for x,y,dx,dy in [(16,51,1,1),(194,51,-1,1),(16,213,1,-1),(194,213,-1,-1)]:
        sh.line(x,y,x+4*dx,y,GREEN,.65); sh.line(x,y,x,y+4*dy,GREEN,.65)
    art(sh,s,17,52)
    sh.text(20,59,'FIG. 1',8,GREEN,'roman')
    sh.text(16,225,'打印校尺',12,GREEN)
    sh.text(16,232,'选择 A4、实际大小 / 100%，打印后用尺核对。',8.7)
    sh.line(17,244,67,244,INK,.4)
    for i in range(11):
        x=17+5*i
        sh.line(x,244,x,244-(3 if i%2==0 else 1.5),INK,.3)
    sh.text(17,250,'0',8,MUTED,'sans'); sh.text(59,250,'50 mm',8,MUTED,'sans')
    sh.text(100,225,'装配顺序',12,GREEN)
    sh.text(100,233,'裁取上界留量，先试卷，逐次修短。',9)
    sh.text(100,241,'按标定直径放卷，再捏形贴在编号处。',9)
    sh.text(100,249,'灰绿茎线印在底纸上，无需另裁纸条。',9)
    sh.text(16,268,'卷纹为方向示意。松卷回弹随纸批、湿度及手法变化。',9,MUTED)
    sh.footer(s,len(doc))


def witness(g):
    reason=g['reason']
    if reason=='longest':
        return f"单件 {g['item']} 需 {g['required']} mm，最长可用原料 {g['maximum']} mm。"
    if reason=='total':
        return f"该批含切损需求 {g['required']} mm，可用总长 {g['available']} mm。"
    if reason=='slots':
        return f"至少 {g['threshold']} mm 的单件有 {g['count']} 件，原料最多容纳 {g['slots']} 件。"
    if reason=='search_limit':
        return f"已搜索 {g['nodes']} 个状态，达到预算。请提高 --limit 重新运行。"
    return f"对称去重后完整枚举 {g['nodes']} 个状态，均无完整放置方案。"


def materials(doc,s,plan):
    items=plan['parts']
    batches={b['id']:b for b in s['batches']}
    for start in range(0,len(items),20):
        sh=Sheet(doc)
        sh.header('02','Material ledger','区间裁长表',f"{s['kits']} 套 × {len(items)} 件   /   {STATUS[plan['status']]}   /   单位 mm")
        sh.rect(16,51,178,10,GREEN)
        for x,t in [(18,'件号'),(35,'纸批 / 色名'),(68,'卷形'),(85,'释放 / 成卷径'),(116,'估计裁长范围¹'),(151,'预裁'),(168,'依据²')]:
            sh.text(x,57.8,t,8,'#FFFFFF')
        for i,(row,p) in enumerate(zip(items[start:start+20],s['parts'][start:start+20])):
            y=68+i*8.2
            if i%2==0: sh.rect(16,y-5.8,178,8.2,TINT)
            b=batches[row['batch']]
            sh.text(18,y,row['id'],8.4,INK,'sans',15)
            sh.rect(35,y-2.7,2.5,2.5,b['color'])
            sh.text(39,y,b['id']+' '+b['name'],8.3,INK,'cn',27)
            sh.text(68,y,FAMILY[row['shape']],8.6)
            lo,hi=p['release']
            sh.text(85,y,f'{lo:g}–{hi:g}',8.4)
            # Display range rounded outward to one decimal.
            sh.text(116,y,f"{math.floor(row['length_low_mm']*10)/10:.1f}–{math.ceil(row['length_high_mm']*10)/10:.1f}",9,INK,'cn',32)
            sh.text(151,y,row['cut_mm'],10,GREEN,'sans',15)
            flag={'ideal':'理想','simulated':'模拟','measured':'实测','assumed':'假设'}[row['origin']]
            sh.text(168,y,flag+(' · 外推' if row['extrapolated'] else ''),8.4)
        sh.line(16,237,194,237)
        sh.text(16,246,'¹ 范围含各件接缝留量；预裁按上界向上取整。每件另计切损 '+str(s['kerf_mm'])+' mm。',9)
        sh.text(16,254,'² 模拟为教学构造。外推指目标直径超出样本观测跨度；假设表示未提供该组样卷。',9,INK,'cn',178)
        sh.text(16,262,'放卷直径在捏形前读取。捏形后的长宽和朝向单独记录在可编辑项目中。',9,MUTED)
        sh.footer(s,len(doc))


def calibration(doc,s,plan):
    groups=[]
    for b in s['batches']:
        used=plan['calibrations'][b['id']]
        groups.extend((b,g,m) for g,m in used.items())
        if not used: groups.append((b,'tight',None))
    for start in range(0,len(groups),4):
        sh=Sheet(doc)
        sh.header('03','Calibration record','纸批标定册','每种纸批与释放方法分别记录。厚度与芯径按该批读数计算。')
        for i,(b,g,m) in enumerate(groups[start:start+4]):
            y=55+i*54
            sh.rect(16,y,3,43,b['color'])
            sh.text(22,y+5,b['id']+'  '+b['name']+'  /  '+{'loose':'闭口松卷','open':'单端无尾开口卷','tight':'紧卷'}[g],13)
            thickness=b['thickness']
            sh.text(22,y+13,f"纸宽 {b['width_mm']:g}  ·  纸厚 {thickness[0]:g}–{thickness[1]:g}  ·  芯径 {b['core_mm']:g} mm",9)
            mm=b['measurement']
            sh.text(22,y+20,f"纸厚 / 芯径  {ORIGIN[mm['origin']]} · {mm['date']} · {mm['source']}",8,MUTED,'cn',168)
            if m:
                low,high=m['fill']; span=m['release_span']
                desc=f"{m['samples']} 个样卷，直径 {span[0]:g}–{span[1]:g} mm" if span else "无样卷，使用录入的假设包络"
                sh.text(22,y+29,f"填充率 {low:.4f}–{high:.4f}   /   "+desc,10,GREEN)
                sh.text(22,y+37,f"{ORIGIN[m['origin']]} · {m['date']} · {m['source']}",8,MUTED,'cn',168)
            else: sh.text(22,y+29,'理想紧卷按环形面积计算。',10,GREEN)
            sh.line(22,y+44,194,y+44)
        sh.footer(s,len(doc))


def cut_maps(doc,s,plan):
    sheets=[]
    for b in s['batches']:
        g=plan['groups'][b['id']]
        if g['status']!='packed':
            sheets.append((b,g,None,0)); continue
        # Each line of the map can show up to five individual cut coordinates.
        for stock in g['stocks']:
            for first in range(0,max(1,len(stock['cuts'])),5):
                sheets.append((b,g,stock,first))
        if not g['stocks']: sheets.append((b,g,None,0))
    parts={p['id']:p for p in plan['parts']}
    for start in range(0,len(sheets),6):
        sh=Sheet(doc)
        sh.header('04','Stock cutting map','原料切图',f"起点为原条左端 0 mm  /  两端各留 {s['trim_each_mm']} mm  /  余料 ≥ {s['reusable_mm']} mm 可复用")
        for i,(b,g,st,first) in enumerate(sheets[start:start+6]):
            y=52+36*i
            if st is None:
                sh.text(16,y+5,b['name']+'  /  '+STATUS[g['status']],12)
                sh.text(16,y+14,witness(g) if 'reason' in g else '该批没有原料或需求。',9,INK,'cn',172)
                continue
            color=b['color']; length=st['length_mm']
            sh.text(16,y+5,st['id']+'   '+b['name'],12,INK,'cn',70)
            sh.text(92,y+5,f"原条 {length} mm  /  {UNIT[st['offcut_kind']]} {st['remaining']} mm",9,GREEN,'cn',100)
            sh.rect(16,y+9,178,6,'#E4E6DA')
            for cut in st['cuts']:
                xx=16+178*cut['start_mm']/length; w=178*(cut['end_mm']-cut['start_mm'])/length
                sh.rect(xx,y+9,w,6,mix(color,PAPER,.40),PAPER,.15)
            for j,c in enumerate(st['cuts'][first:first+5]):
                x=16+(j%3)*59; row=y+22+7*(j//3)
                pid=c['unit'].split('.',1)[1]
                sh.text(x,row,f"{c['unit']}   {c['start_mm']}→{c['end_mm']}  ({parts[pid]['cut_mm']})",8,INK,'cn',55)
            if not st['cuts']: sh.text(16,y+23,'保留整条，无需修边。',9,MUTED)
            sh.line(16,y+32,194,y+32)
        sh.text(16,272,'括号为预裁长。坐标表供量尺复核；色带按各原条长度归一显示。',8,MUTED)
        sh.footer(s,len(doc))


def write_print(directory,s,plan):
    doc=fitz.open()
    plate(doc,s,plan);materials(doc,s,plan);calibration(doc,s,plan);cut_maps(doc,s,plan)
    doc.set_metadata({'title':s['title']+' — Curl Allowance','author':'Curl Allowance','subject':origins(s)})
    doc.subset_fonts()
    doc.save(str(Path(directory)/'kit.pdf'),garbage=4,deflate=True,no_new_id=True)
    svg=doc[0].get_svg_image()
    root,separator,body=svg.partition('>')
    # MuPDF's viewBox is in PDF points. Explicit mm preserve the print scale in CSS/SVG.
    root=re.sub(r'\bwidth="[^"]+"', 'width="210mm"', root, count=1)
    root=re.sub(r'\bheight="[^"]+"', 'height="297mm"', root, count=1)
    (Path(directory)/'placement.svg').write_text(root+separator+body,encoding='utf-8')
    doc.close()
