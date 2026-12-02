"""Build a two-sided, true-size printer target; simulate registration and fold offsets."""
import json
from pathlib import Path
import pymupdf as pdf
from PIL import Image,ImageOps,ImageDraw
from build import prepare_fonts,txt,save
from plates import W,H,BLUE,DARK,FAINT,RUST,line,oval

ROOT=Path(__file__).resolve().parents[1];BOOK=ROOT/"book";OUT=ROOT/"evidence"
MM=72/25.4;PAGE_X=297;PAGE_Y=210
# Deliberately asymmetric coordinates distinguish a wrong flip edge.
MARKS=[("A",26,27),("B",270,33),("C",31,176),("D",265,169)]
SCALE=2.0 # render physical PDF at 144 dpi
PPM=MM*SCALE

def pt(x,y):return x*MM,y*MM
def label(p,x,y,t,size=11,color=DARK):
    txt(p,x*MM,y*MM,t,size,"sans",color)
def ln(p,x,y,x2,y2,c=DARK,w=.65):
    line(p,pt(x,y),pt(x2,y2),c=c,w=w)

def target(p,x,y,front):
    if front:
        for dx,dy in ((0,1),(1,0)):
            ln(p,x-6*dx,y-6*dy,x+6*dx,y+6*dy,DARK,1.05)
        for i in (-2,-1,1,2):
            ln(p,x+i,y-.55,x+i,y+.55,DARK,.5);ln(p,x-.55,y+i,x+.55,y+i,DARK,.5)
    else:
        for radius in (.33,1,2):
            oval(p,*pt(x-radius,y-radius),*pt(x+radius,y+radius),
                 RUST if radius<.5 else None,RUST,.6)

def gauge(p):
    for i in range(101):
        d=3 if i%10==0 else 1.6 if i%5==0 else .8
        ln(p,60+i,119,60+i,119-d,BLUE)
        ln(p,218,52+i,218+d,52+i,BLUE)
    ln(p,60,119,160,119,BLUE);ln(p,218,52,218,152,BLUE)
    label(p,60,127,"横向长度 100 mm",10,BLUE);label(p,221,103,"100 mm",10,BLUE)

def build_cal():
    prepare_fonts(Path(__file__).read_text())
    d=pdf.open()
    for front in (True,False):
        p=d.new_page(width=2*W,height=H)
        label(p,50,28 if front else 192,"双面对位样张  /  "+("正面" if front else "反面"),24)
        if front:
            for n,t in enumerate((
                    "单独打印这一张。A4 横向，双面，实际大小 100%，短边翻转。",
                    "先量两段 100 mm 标尺。把本面向着自己，对光看四个十字与背面圆心。",
                    "四角各量水平和垂直偏差。竖放的针尖或铅笔可帮助判断圆心。",
                    "两道细圈的半径为 1 和 2 mm。建议先争取四角偏差均在内圈以内。",
                    "差值在四角近似相同，多为平移。误差向边缘加大时检查缩放或歪斜。")):
                label(p,50,46+n*9,t,11)
            gauge(p)
            label(p,50,149,"按上下折线压出中折，再摊开，检查折痕是否落在下方尺的 0 处。",11)
            for i in range(-5,6):
                h=4 if i in (-5,0,5) else 2
                ln(p,148.5+i,169-h,148.5+i,169+h,BLUE)
            ln(p,139,169,158,169,BLUE)
            # Place the center numeral directly under the central tick. Flank
            # labels sit outboard with leader lines so they remain legible.
            label(p,147.6,181,"0",9)
            ln(p,143.5,173,139.5,176,BLUE);label(p,134,179,"−5",9)
            ln(p,153.5,173,157.5,176,BLUE);label(p,158,179,"+5 mm",9)
        else:
            label(p,93,98,"把正面朝向自己，对光看圆心与十字。",11)
            label(p,93,107,"四角字母应两面相配，记下每个圆心偏离的方向和距离。",11)
        for name,x,y in MARKS:
            xx=x if front else PAGE_X-x
            target(p,xx,y,front)
            label(p,xx+5,y-6,name,11,BLUE if front else RUST)
        for y0,y1 in ((7,19),(191,203)):
            ln(p,148.5,y0,148.5,y1,BLUE)
    save(d,BOOK/"duplex-calibration.pdf","书脊合拢的时刻 · 双面对位样张")

def image_of(p):
    pix=p.get_pixmap(matrix=pdf.Matrix(SCALE,SCALE),alpha=False)
    return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)

def offset_measurements():
    with pdf.open(BOOK/"duplex-calibration.pdf") as d:
        assert len(d)==2
        front=image_of(d[0]);back=ImageOps.mirror(image_of(d[1]))
        # Cross and circle centers are derived from ink in high-resolution raster
        # tiles. Their color separation avoids measuring text and fold marks.
        def center(im,x,y,red):
            u,v=round(x*PPM),round(y*PPM)
            r=round((3 if red else 2.7)*PPM); points=[]
            crop=im.crop((u-r,v-r,u+r+1,v+r+1))
            for j in range(crop.height):
                for i in range(crop.width):
                    a,b,c=crop.getpixel((i,j))
                    if (a-b>70 if red else max(a,b,c)<130):
                        points.append((u-r+i,v-r+j))
            assert points,(x,y)
            return tuple(sum(q[k] for q in points)/len(points) for k in (0,1))
        originals=[center(front,x,y,False) for _,x,y in MARKS]
        trials=[]
        for dx,dy,scale in [(0,0,1),(.5,-.5,1),(1,-1,1),(-2,1,1),(0,0,.99),(0,0,1.01)]:
            ox,oy=front.width/2,front.height/2
            # PIL maps output samples back to their locations in the rear raster.
            tx=ox*(1-1/scale)-dx*PPM/scale;ty=oy*(1-1/scale)-dy*PPM/scale
            changed=back.transform(back.size,Image.Transform.AFFINE,(1/scale,0,tx,0,1/scale,ty),Image.Resampling.BILINEAR,fillcolor="white")
            found={}
            for (name,x,y),(fx,fy) in zip(MARKS,originals):
                expected=((fx-ox)*(scale-1)/PPM+dx,(fy-oy)*(scale-1)/PPM+dy)
                rx,ry=center(changed,x+expected[0],y+expected[1],True)
                measured=((rx-fx)/PPM,(ry-fy)/PPM)
                assert max(abs(a-b) for a,b in zip(expected,measured))<.26,(name,expected,measured)
                found[name]=[round(a,3) for a in measured]
            trials.append({"dx_mm":dx,"dy_mm":dy,"scale":scale,"front_view_back_mark_delta_mm":found})
        # Contact views preserve the real exported, mirrored-through-paper result.
        proof=Image.blend(front,back,.5)
        proof.thumbnail((930,650))
        proof.save(OUT/"calibration-through-paper.png",optimize=True)
        return trials

def fold_trial():
    with pdf.open(BOOK/"three-sheets.pdf") as doc:
        im=image_of(doc[5])
    x0=round(W*SCALE);y0=round(H*SCALE/2)
    def is_red(x,y):
        r,g,b=im.getpixel((x,y));return r-g>65
    def red_mid(x):
        pts=[y for y in range(y0-12,y0+13) if is_red(x,y)]
        assert pts
        return (min(pts)+max(pts))/2
    offsets=[]
    for mm in (-5,-2,-1,-.5,0,.5,1,2,5):
        x=x0+round(mm*PPM)
        levels=[red_mid(q) for q in range(x-round(3*PPM),x+round(3*PPM)+1)]
        offsets.append({"fold_x_offset_mm":mm,"both_sides_visible":True,
                        "line_midpoint_range_mm":round((max(levels)-min(levels))/PPM,3)})
    occluded=[]
    for mm in (0,.25,.5,1,2):
        cols=round(mm*PPM);t=im.copy()
        if cols:ImageDraw.Draw(t).rectangle((x0-cols//2,0,x0-cols//2+cols-1,t.height-1),fill="white")
        blanks=0
        for x in range(x0-20,x0+21):
            if all((lambda rgb:rgb[0]-rgb[1]<=65)(t.getpixel((x,y))) for y in range(y0-8,y0+9)):blanks+=1
        assert blanks==cols
        occluded.append({"simulated_unprinted_crease_mm":mm,"visible_wire_gap_mm":round(blanks/PPM,3)})
    return offsets,occluded

def run():
    build_cal()
    offsets,missing=fold_trial()
    report={"input":"actual 6th press face and both calibration faces rasterized at 144 dpi",
            "pixel_mm":round(1/PPM,4),"duplex_target_trials":offset_measurements(),
            "fold_position_trials":offsets,"crease_occlusion_trials":missing,
            "limit":"Ideal flat-paper raster simulation only. The center uses a single printed face. Stock, ink cracking, driver scaling, offset and human folding were not physically measured."}
    (OUT/"V3-calibration.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print("verified one two-sided target, 6 duplex transforms, 9 fold positions, 5 crease widths")

if __name__=="__main__":
    run()
