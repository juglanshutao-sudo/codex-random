"""Draw the same millimetre primitives into full-size SVG and PDF pages."""
from html import escape
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

INK, MUTE, RUST, LIGHT = "#182c28", "#536661", "#9b472b", "#c9d2cb"
WASTE = "#e5e9e3"
W, H = 297., 210.
pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


class Page:
    def __init__(self, pdf):
        self.pdf = pdf
        self.svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">']

    def line(self,x,y,xx,yy,color=INK,weight=.24,dash=None):
        c = self.pdf
        c.setStrokeColor(HexColor(color))
        c.setLineWidth(weight*mm)
        c.setDash([v*mm for v in dash] if dash else [])
        c.line(x*mm, (H-y)*mm, xx*mm, (H-yy)*mm)
        style = ' stroke-dasharray="'+' '.join(map(str,dash))+'"' if dash else ''
        self.svg.append(f'<line x1="{x}" y1="{y}" x2="{xx}" y2="{yy}" stroke="{color}" stroke-width="{weight}"{style}/>')

    def poly(self,points,color):
        c = self.pdf
        p = c.beginPath()
        for i,(x,y) in enumerate(points):
            (p.moveTo if i == 0 else p.lineTo)(x*mm,(H-y)*mm)
        p.close()
        c.setFillColor(HexColor(color))
        c.drawPath(p,fill=1,stroke=0)
        vertices = ' '.join(f'{x},{y}' for x,y in points)
        self.svg.append(f'<polygon fill="{color}" points="{vertices}"/>')

    def text(self,x,y,value,size=3.2,color=INK,font="STSong-Light",anchor="start"):
        c = self.pdf
        c.setFillColor(HexColor(color))
        c.setFont(font,size*mm)
        write = {"start":c.drawString, "middle":c.drawCentredString, "end":c.drawRightString}[anchor]
        write(x*mm,(H-y)*mm,value)
        family = {'STSong-Light':'Noto Serif CJK SC, serif','Times-BoldItalic':'Georgia, serif',
                  'Courier':'monospace', 'Helvetica':'Arial,sans-serif'}[font]
        style = ' font-weight="bold" font-style="italic"' if font=="Times-BoldItalic" else ''
        self.svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="{family}" fill="{color}" text-anchor="{anchor}"{style}>{escape(value)}</text>')

    def save(self,filename):
        Path(filename).write_text('\n'.join(self.svg+['</svg>'])+'\n',encoding='utf-8')
        self.pdf.showPage()


def header(page, job, number, title, en, desc):
    s = job["stock"]
    page.text(15,13,"分规走几步  /  木作合榫纸样",3.3)
    page.text(282,13,f"PAIR {job['id']}    {number} / 3",3,MUTE,"Courier","end")
    page.line(15,17,282,17,INK,.4)
    page.text(15,31,title,8)
    page.text(63,31,en,6,RUST,"Times-BoldItalic")
    page.text(15,41,desc,3.5)
    page.text(282,41,f"{s['width']:g} mm   /   {job['selected']['count']} TAILS",3,MUTE,"Courier","end")


def foot(page, job):
    page.line(15,175,282,175,INK,.3)
    page.text(15,183,"打印校验",4.4)
    page.text(15,191,"A4 横向  ·  单面  ·  实际大小 100%",3.2)
    page.text(15,198,"每张分别量横、竖两轴。",3.2,MUTE)
    x, y = 118, 196
    page.line(x,y,x+50,y,INK,.24)
    page.line(x,y-10,x,y,INK,.24)
    page.line(x-1.5,y-10,x+1.5,y-10,INK,.24)
    for i in range(51):
        h = 2.8 if i%10==0 else (1.9 if i%5==0 else .95)
        page.line(x+i,y,x+i,y+h,INK,.18)
    page.text(x+25,y-2.4,"50 mm",3,INK,"Courier","middle")
    page.text(x-2.5,y-4,"10 mm",2.7,INK,"Courier","end")
    page.text(282,187,"配对纸样  ·  零间隙名义尺寸",3.3,INK,anchor="end")
    page.text(282,195,"精配时，以实切尾板向针板过线。",3.3,MUTE,anchor="end")


def cross(p,x,y,half):
    p.line(x-half,y-half,x+half,y+half,MUTE,.16)
    p.line(x-half,y+half,x+half,y-half,MUTE,.16)


def board(page,job,is_tail):
    s, row = job["stock"], job["selected"]
    if is_tail:
        header(page,job,1,"尾板贴样","Tails","外面朝上贴第一段，沿两条虚线跨过端面，余段贴至内面。")
        face,end = s['pin_thickness'],s['tail_thickness']
        sections = [job['root'],job['tip'],job['tip'],job['root']]
        sides, parity = ('A','B'),0
    else:
        header(page,job,2,"针板贴样","Pins","以同一实物基准边 A 对齐纸样右侧，核对实切尾板后再划线。")
        face,end = s['tail_thickness'],s['pin_thickness']
        sections = [job['pin_outer_from_b']]*2+[job['pin_inner_from_b']]*2
        sides, parity = ('B','A'),1
    w = s['width']
    x = (W-w)/2
    h = 2*face+end
    y = 106-h/2
    ys = [y,y+face,y+face+end,y+h]
    page.text(x,y+h+4.4,sides[0],3.4,RUST,"Courier","end")
    page.text(x+w,y+h+4.4,sides[1],3.4,RUST,"Courier")
    for j,(up,down) in enumerate(zip(sections,sections[1:])):
        y0,y1=ys[j:j+2]
        for i in range(len(up)-1):
            if i%2 == parity:
                points = [(x+up[i],y0),(x+up[i+1],y0),(x+down[i+1],y1),(x+down[i],y1)]
                page.poly(points,WASTE)
                mid = x+(up[i]+up[i+1]+down[i]+down[i+1])/4
                r = min(1.15,(up[i+1]-up[i]+down[i+1]-down[i])/8,(y1-y0)/4)
                cross(page,mid,(y0+y1)/2,r)
        for a,b in zip(up,down):
            page.line(x+a,y0,x+b,y1)
        page.text(x-2,(y0+y1)/2+.7,['外面','端面','内面'][j],2.9,MUTE,anchor='end')
    # The removable handle stays attached while both boards are cut and paired.
    middle = x + w / 2
    neck = min(8., w / 2)
    left, right = middle - neck / 2, middle + neck / 2
    xl, xr = middle - 34., middle + 34.
    top, base = y - 10., y - 2.
    outline = [(left, y), (left, base), (xl, base), (xl, top),
               (xr, top), (xr, base), (right, base), (right, y)]
    for (xa, ya), (xb, yb) in zip(outline, outline[1:]):
        page.line(xa, ya, xb, yb)
    identity = '尾板' if is_tail else '针板'
    datum = 'A 在左' if is_tail else 'A 在右'
    page.text(middle,top+3.4,f"{job['id']}   {identity}   {datum}",2.9,INK,anchor="middle")
    page.text(middle,top+6.8,"自纸耳向下：外面 → 端面 → 内面",2.6,INK,anchor="middle")
    for j,yp in enumerate(ys):
        fold = j in (1,2)
        if j == 0:
            page.line(x,yp,x+w,yp,MUTE,.12,(.65,.65))
            page.line(x,yp,left,yp)
            page.line(right,yp,x+w,yp)
        else:
            page.line(x,yp,x+w,yp,RUST if fold else INK,.22,(1.25,.8) if fold else None)
    page.text(15,163,f"两肩线距端面各 {face:g} mm  /  端面厚 {end:g} mm",3.2)
    page.text(282,163,"灰底 × 挖除     白底保留     虚线折角     沿外轮廓连纸耳裁下",3.2,anchor="end")
    foot(page,job)


def gauge(page,job):
    s, r = job['stock'], job['selected']
    w, n, pitch = s['width'], r['count'], r['pitch']
    header(page,job,3,"分规走尺","Divider walk","将实尺靠在尾板端面，A 对 A。用两排小十字核对尾尖的左右界。")
    page.text(15,55,"分规张距",3.2,MUTE)
    page.text(15,67,f"{pitch:.3f} mm",7.6,RUST,"Times-BoldItalic")
    page.text(110,55,"起点距各自板边",3.2,MUTE)
    page.text(110,65,f"A  {s['edge_a']:g} mm    B  {s['edge_b']:g} mm",4.5,INK,"Courier")
    page.text(215,55,"尾根净宽 / 凿刃宽",3.2,MUTE)
    page.text(215,65,f"{r['root_tail']:.3f} / {s['chisel']:g} mm",4.5,INK,"Courier")
    x = (W-w)/2
    page.text(x,83,"A",3.5,RUST,"Courier")
    page.text(x+w,83,"B",3.5,RUST,"Courier","end")
    page.line(x,88,x+w,88)
    for i in range(int(w)+1):
        h = 3.7 if i%10 == 0 else (2.4 if i%5==0 else 1)
        page.line(x+i,88,x+i,88+h,MUTE,.16)
    for y,stations,caption in [(104,job['from_a'],'A 起步'),(115,job['from_b'],'B 起步')]:
        page.line(x,y,x+w,y,LIGHT,.18)
        page.text(x-2,y+.9,caption,2.7,MUTE,anchor="end")
        for p in stations:
            page.line(x+p,y-2,x+p,y+2,RUST,.24)
            page.line(x+p-1.1,y,x+p+1.1,y,RUST,.24)
    page.text(15,135,"端到端检查",4.5)
    if n == 1:
        page.text(15,144,"单尾无需走内针。直接对两端半针起点，中间跨度即为尾尖宽。",3.3)
    else:
        page.text(15,144,f"每侧起点已算一处，再走 {n-1} 步得到本侧其余界线。第 {n} 步仅用于校验，跨过对侧起点 {r['pin_outer']:.3f} mm。",3.3)
    page.text(15,154,f"从 A 边量，第 {n} 步落在 {job['step_last_a']:.3f} mm；反走落在 {job['step_last_b']:.3f} mm。落点超出板边时可用延长直尺。",3.3)
    page.text(15,164,f"斜角 {s['angle_deg']:.3f}°（自直角线量）  /  单侧偏移 {r['run']:.3f} mm  /  板宽 {w:g} mm",3.2,MUTE)
    foot(page,job)


def export_pages(job,folder):
    pdf = canvas.Canvas(str(folder/'pair.pdf'),pagesize=(W*mm,H*mm),invariant=True)
    pdf.setTitle("Divider walk - pair "+job['id'])
    for name,draw in [('01-tails',lambda p:board(p,job,True)),('02-pins',lambda p:board(p,job,False)),('03-dividers',lambda p:gauge(p,job))]:
        page=Page(pdf)
        draw(page)
        page.save(folder/(name+'.svg'))
    pdf.save()
