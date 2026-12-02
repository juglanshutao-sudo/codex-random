"""One vector scene graph, rendered as portable SVG and Pillow PNG frames."""
from __future__ import annotations
import html
import math
import os
import random
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from .templates import PALETTES
from .ik import rotate


@lru_cache(maxsize=64)
def _font(size, serif=False):
    explicit = os.environ.get("PINJOINT_FONT")
    if explicit:
        try:
            return ImageFont.truetype(explicit,size)
        except OSError as e:
            raise ValueError(f"PINJOINT_FONT cannot be opened: {explicit}") from e
    stem = "DejaVuSerif" if serif else "DejaVuSans"
    for path in (f"/usr/share/fonts/truetype/dejavu/{stem}.ttf", f"{stem}.ttf"):
        try:
            return ImageFont.truetype(path,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def _light(color, amount=.2):
    rgb = tuple(int(color[i:i+2],16) for i in (1,3,5))
    return "#"+"".join(f"{round(x+(255-x)*amount):02x}" for x in rgb)


class Scene:
    def __init__(self,width,height):
        self.width,self.height = width,height
        self.items=[]
    def polygon(self,points,fill,stroke=None,width=1):
        self.items.append(("polygon",[tuple(map(float,p)) for p in points],fill,stroke,float(width)))
    def ellipse(self,box,fill,stroke=None,width=1):
        self.items.append(("ellipse",tuple(map(float,box)),fill,stroke,float(width)))
    def line(self,points,fill,width=1):
        self.items.append(("line",[tuple(map(float,p)) for p in points],fill,None,float(width)))
    def text(self,xy,text,size,fill,serif=False):
        self.items.append(("text",tuple(map(float,xy)),str(text),int(size),fill,serif))
    def png(self,scale=1):
        w,h=self.width*scale,self.height*scale
        im=Image.new("RGB",(w,h),"white")
        draw=ImageDraw.Draw(im)
        for item in self.items:
            kind=item[0]
            if kind=="text":
                _,xy,text,size,fill,serif=item
                draw.text(tuple(v*scale for v in xy),text,font=_font(size*scale,serif),fill=fill,anchor="lt")
                continue
            _,pts,fill,stroke,width=item
            lw=max(1,round(width*scale))
            if kind=="ellipse":
                draw.ellipse(tuple(v*scale for v in pts),fill=fill,outline=stroke,width=lw)
            elif kind=="polygon":
                pp=[(x*scale,y*scale) for x,y in pts]
                draw.polygon(pp,fill=fill)
                if stroke: draw.line(pp+[pp[0]],fill=stroke,width=lw,joint="curve")
            else:
                draw.line([(x*scale,y*scale) for x,y in pts],fill=fill,width=lw,joint="curve")
        return im
    def svg(self):
        out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" viewBox="0 0 {self.width} {self.height}" role="img">',
             '<title>Pinjoint Score — generated animation frame</title>']
        for item in self.items:
            kind=item[0]
            if kind=="text":
                _,xy,text,size,fill,serif=item
                font="Georgia, DejaVu Serif, serif" if serif else "DejaVu Sans, sans-serif"
                out.append(f'<text x="{xy[0]:.3f}" y="{xy[1]+size*.92:.3f}" font-family="{font}" font-size="{size}" fill="{fill}">{html.escape(text)}</text>')
                continue
            _,pts,fill,stroke,width=item
            attrs=f'fill="{fill or "none"}" stroke="{stroke or "none"}" stroke-width="{width:.3f}"'
            if kind=="ellipse":
                x1,y1,x2,y2=pts
                out.append(f'<ellipse cx="{(x1+x2)/2:.3f}" cy="{(y1+y2)/2:.3f}" rx="{(x2-x1)/2:.3f}" ry="{(y2-y1)/2:.3f}" {attrs}/>')
            elif kind=="polygon":
                p=" ".join(f"{x:.3f},{y:.3f}" for x,y in pts)
                out.append(f'<polygon points="{p}" {attrs}/>')
            else:
                p=" ".join(f"{x:.3f},{y:.3f}" for x,y in pts)
                out.append(f'<polyline points="{p}" fill="none" stroke="{fill}" stroke-width="{width:.3f}" stroke-linecap="round" stroke-linejoin="round"/>')
        out.append('</svg>')
        return "\n".join(out)+"\n"


def build_scene(score,pose,*,diagnostic=False,size=None):
    stage=score.get("stage",{})
    w,h=size or (stage.get("width",1000),stage.get("height",720))
    scene=Scene(w,h)
    palette=PALETTES[stage.get("palette","paper")]
    def color(key): return palette.get(key,key if isinstance(key,str) and key.startswith("#") else palette["accent"])
    scene.polygon([(0,0),(w,0),(w,h),(0,h)],palette["background"])
    # Grain is fixed in stage coordinates, so static paper does not shimmer.
    rng=random.Random(1414)
    grain=stage.get("grain",.35)
    for _ in range(round(550*grain)):
        x,y=rng.uniform(0,w),rng.uniform(0,h)
        scene.line([(x,y),(x+rng.uniform(1,3),y+.5)],_light(palette["floor"],.55),.6)
    header=125 if stage.get("show_title",True) else 28
    footer=63
    xmin,ymin,xmax,ymax=stage.get("bounds",[-2.7,-.45,2.7,3.7])
    scale=min((w-80)/(xmax-xmin),(h-header-footer)/(ymax-ymin))
    left=(w-scale*(xmax-xmin))/2
    top=header+(h-header-footer-scale*(ymax-ymin))/2
    def xy(p): return left+(p[0]-xmin)*scale,top+(ymax-p[1])*scale
    def poly(points,fill,stroke=None,width=1): scene.polygon([xy(p) for p in points],color(fill),color(stroke) if stroke else None,width)
    def ell(center,rx,ry,fill,stroke=None,width=1):
        a,b=xy([center[0]-rx,center[1]+ry]),xy([center[0]+rx,center[1]-ry])
        scene.ellipse([*a,*b],color(fill) if fill else None,color(stroke) if stroke else None,width)
    def line(points,fill,width=1): scene.line([xy(p) for p in points],color(fill),width)
    if stage.get("backdrop","arch")=="arch":
        cx=(xmin+xmax)/2; rad=min((xmax-xmin)*.29,1.65); cy=.95
        arch=[[cx-rad,0],[cx-rad,cy]]+[[cx+rad*math.cos(a),cy+rad*math.sin(a)] for a in [math.pi-i*math.pi/40 for i in range(41)]]+[[cx+rad,0]]
        poly(arch,"backdrop")
        line([[cx-rad+.08,.02],[cx-rad+.08,cy]],"floor",1)
    elif stage.get("backdrop")=="sun":
        ell([.5,1.85],1.3,1.3,"backdrop")
        for y in (.3,.5,.7): line([[xmin+.4,y],[xmax-.4,y]],"floor",1)
    else:
        for x in range(math.ceil(xmin),math.floor(xmax)+1): line([[x,0],[x,ymax-.35]],"backdrop",1)
        for y in (.5,1,1.5,2,2.5,3): line([[xmin+.1,y],[xmax-.1,y]],"backdrop",1)
    poly([[xmin,ymin],[xmax,ymin],[xmax,0],[xmin,0]],"floor")
    line([[xmin,0],[xmax,0]],"muted",1)
    root=pose["root"]; rot=math.radians(pose["rotation"])
    def body(p): return (rotate(p,rot)+root).tolist()
    ell([root[0]+.05,-.015],.66,.075,"shadow")
    rig=score["rig"]
    torso_h=rig.get("torso_height",.82)
    def segment(a,b,width,fill):
        dx,dy=b[0]-a[0],b[1]-a[1]
        dist=math.hypot(dx,dy)
        if dist<1e-12: return
        nx,ny=-dy/dist,dx/dist
        # The asymmetric taper is rigid in the link frame, unlike a rubber stroke.
        cap=width*.36
        pts=[[a[0]+nx*width*.55-dx/dist*cap,a[1]+ny*width*.55-dy/dist*cap],
             [b[0]+nx*width*.40+dx/dist*cap,b[1]+ny*width*.40+dy/dist*cap],
             [b[0]-nx*width*.40+dx/dist*cap,b[1]-ny*width*.40+dy/dist*cap],
             [a[0]-nx*width*.55-dx/dist*cap,a[1]-ny*width*.55-dy/dist*cap]]
        poly([[x+.018,y-.018] for x,y in pts],"shadow")
        poly(pts,fill,"ink",.9)
        line([[a[0]+nx*width*.26,a[1]+ny*width*.26],[b[0]+nx*width*.20,b[1]+ny*width*.20]],_light(color(fill),.23),.8)
    def pin(p,r=.046):
        ell(p,r,r,"pin","ink",.65)
        ell(p,r*.25,r*.25,"ink")
    def limb(name):
        c=rig["chains"][name]; ps=pose["chains"][name]["points"]
        fill=c.get("color","near"); width=c.get("width",.14)
        for a,b in zip(ps,ps[1:]): segment(a,b,width,fill)
        for p in ps[:-1]: pin(p)
        p=ps[-1]; tip=c.get("tip","round")
        if tip=="hand": ell(p,.078,.092,"skin","ink",.8)
        elif tip=="foot":
            side=-1 if c["anchor"][0]<0 else 1
            foot=[[p[0]-.075,p[1]+.06],[p[0]+.075,p[1]+.06],[p[0]+side*.20,p[1]-.02],[p[0]+side*.21,p[1]-.075],[p[0]-side*.08,p[1]-.075]]
            poly(foot,"ink")
        elif tip=="round": pin(p,.065)
    ordered=sorted(rig["chains"],key=lambda n:rig["chains"][n].get("depth",0))
    for n in ordered:
        if rig["chains"][n].get("depth",0)<0: limb(n)
    torso=[[-.26,-.10],[.26,-.10],[.32,torso_h*.80],[.20,torso_h],[-.20,torso_h],[-.32,torso_h*.80]]
    poly([body(p) for p in torso],"torso","ink",1.0)
    # Fold and seam follow the torso transform rather than the camera.
    line([body([0,-.08]),body([0,torso_h-.06])],_light(palette["torso"],.25),1.0)
    poly([body([-.18,torso_h]),body([0,torso_h-.19]),body([.18,torso_h])],"skin")
    for y in (.22,.43,.61): pin(body([.08,y]),.018)
    segment(body([0,torso_h-.02]),body([0,torso_h+.15]),.13,"skin")
    head=body([0,torso_h+.30]); radius=rig.get("head_radius",.205)
    ell(head,radius,radius*1.07,"skin","ink",1)
    # Hair and a small folded cap make the character legible at contact-sheet size.
    hair=[[-radius,.04],[-radius*.95,radius*.65],[-.06,radius*1.08],[radius*.82,radius*.78],[radius,.17],[radius*.35,.16],[.01,radius*.46],[-radius*.60,.12]]
    poly([(rotate(p,rot)+head).tolist() for p in hair],"ink")
    for ex in (-.066,.065): ell((rotate([ex,.015],rot)+head).tolist(),.012,.016,"ink")
    line([(rotate([-.042,-.085],rot)+head).tolist(),(rotate([.032,-.085],rot)+head).tolist()],"ink",1)
    for n in ordered:
        if rig["chains"][n].get("depth",0)>=0: limb(n)
    for prop in stage.get("props",[]):
        p=list(prop["position"])
        if "attach" in prop:
            tip=pose["chains"][prop["attach"]]["points"][-1]
            p=[p[0]+tip[0],p[1]+tip[1]]
        r=prop.get("size",.2); fill=prop.get("color","accent")
        if prop["shape"]=="circle": ell(p,r,r,fill,"ink",1)
        elif prop["shape"]=="diamond": poly([[p[0]-r,p[1]],[p[0],p[1]+r],[p[0]+r,p[1]],[p[0],p[1]-r]],fill,"ink",1)
        else: poly([[p[0]-r,p[1]-r],[p[0]+r,p[1]-r],[p[0]+r,p[1]+r],[p[0]-r,p[1]+r]],fill,"ink",1)
    if diagnostic:
        for name,c in pose["chains"].items():
            goal=c["target"]; actual=c["points"][-1]
            fill="accent" if c["residual"]>2e-4 else "ink"
            line([[goal[0]-.055,goal[1]],[goal[0]+.055,goal[1]]],fill,1.5)
            line([[goal[0],goal[1]-.055],[goal[0],goal[1]+.055]],fill,1.5)
            line([goal,actual],fill,1)
            if c["locked"]:
                ell(goal,.085,.085,None,"accent",1.3)
            tx,ty=xy(actual)
            scene.text((tx+10,ty-16),f"{name}: {c['residual']:.4f}",11,palette["ink"])
        # Distinguish requested and corrected root positions.
        if pose["contact"]["root_correction"]>1e-5:
            line([pose["root_requested"],root],"accent",2)
            ell(pose["root_requested"],.04,.04,"accent")
    if stage.get("show_title",True):
        scene.text((40,26),"PINJOINT  /  PAPER THEATRE",12,palette["muted"])
        title=score.get("title","Untitled score")
        fs=min(29,max(17,round((w-105)/(max(len(title),1)*.55))))
        scene.text((39,51),title,fs,palette["ink"],True)
        scene.text((41,91),stage.get("subtitle","A saved score, a composed gesture"),13,palette["muted"])
        scene.line([(40,117),(w-40,117)],palette["floor"],1)
    cue=""
    for c in sorted(score.get("cues",[]),key=lambda c:c["time"]):
        if c["time"]<=pose["time"]+1e-10: cue=c["label"]
    scene.text((40,h-49),cue,13,palette["ink"])
    txt=f"{pose['time']:05.2f} s  /  {score['duration']:.2f} s"
    scene.text((w-192,h-49),txt,12,palette["muted"])
    scene.line([(40,h-19),(w-40,h-19)],palette["floor"],2)
    scene.line([(40,h-19),(40+(w-80)*pose["time"]/score["duration"],h-19)],palette["accent"],3)
    return scene


def contact_sheet(score,frames,count=8,width=1500,diagnostic=False):
    count=min(count,len(frames))
    indices=sorted(set(round(i*(len(frames)-1)/max(1,count-1)) for i in range(count)))
    columns=4 if count>4 else count
    rows=math.ceil(len(indices)/columns)
    thumb_w=width//columns
    thumb_h=round(thumb_w*.72)
    sheet=Image.new("RGB",(width,rows*thumb_h+65),PALETTES[score.get("stage",{}).get("palette","paper")]["background"])
    draw=ImageDraw.Draw(sheet)
    draw.text((22,17),score.get("title","Score contact sheet"),font=_font(25,True),fill="#213b4b")
    for i,index in enumerate(indices):
        image=build_scene(score,frames[index],diagnostic=diagnostic).png(scale=1)
        image=image.resize((thumb_w,thumb_h),Image.Resampling.LANCZOS)
        sheet.paste(image,((i%columns)*thumb_w,65+(i//columns)*thumb_h))
    return sheet
