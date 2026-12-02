"""Find two images of a physical cutout and plot their measured ray paths."""
import math
import numpy as np
from PIL import Image, ImageDraw

from chamber import NAMES, camera_rays, trace
from print_layout import INK, PAPER, font

PAINT = ("#ffcf65","#fc8296")

def select_pixels(doc,act,slides,ids,orders):
    h,w=ids.shape
    visible=[int(i) for i in np.unique(ids) if i<4]
    if not visible:
        return []
    # The first choice is the bird. If the camera misses it, follow another slide.
    priority=[i for i in (1,2,3,0) if i in visible]
    repeated=[i for i in priority if len(np.unique(orders[ids==i]))>1]
    object_id=(repeated or priority)[0]
    bands=np.unique(orders[ids==object_id])
    def candidates(band):
        ix=np.flatnonzero((ids==object_id)&(orders==band))
        ix=ix[::max(1,math.ceil(len(ix)/4096))]
        y,x=np.divmod(ix,w)
        slopes=camera_rays(x,y,w,h,act)
        end=trace(act["origin"],slopes,doc["mirrors"],slides)[3]
        return ix,end
    ix,end=candidates(bands[0])
    i=np.argmin(np.linalg.norm(end-np.median(end,axis=0),axis=1))
    target=end[i]
    selected=[int(ix[i])]
    alternatives=[]
    for band in bands[1:]:
        ix,end=candidates(band)
        distances=np.linalg.norm(end-target,axis=1)
        i=np.argmin(distances)
        alternatives.append((float(distances[i]),int(band),int(ix[i])))
    if alternatives:
        # Among close physical matches prefer the more extensively reflected image.
        nearby=[r for r in alternatives if r[0]<=.035]
        chosen=max(nearby,key=lambda r:r[1]) if nearby else min(alternatives)
        selected.append(chosen[2])
    return [(p%w,p//w) for p in selected]

def study_sheet(art,doc,index,rays):
    board=Image.new("RGB",(1032,598),PAPER);d=ImageDraw.Draw(board)
    def label(x,y,s,sz=15,color=INK):
        d.text((x,y),s,font=font(sz),fill=color,anchor="lt")
    label(28,19,"THE ESTUARY   /   OPTICAL STUDY",14)
    label(28,45,"Two images, one stage" if len(rays)==2 else "A ray through the stage",40)
    label(28,104,f"PLATE {index:02d}   /   IMAGE FIELD",15)
    label(606,104,"INSIDE THE THREE MIRRORS   /   PLAN VIEW",15)
    h,w=art.shape[:2]
    left,top,sw=28,138,552
    sh=round(sw*h/w)
    board.paste(Image.fromarray(art).resize((sw,sh),Image.Resampling.LANCZOS),(left,top))
    x0,y0,x1,y1=608,142,1002,430
    d.rectangle((x0,y0,x1,y1),fill="#173843")
    verts=np.asarray(doc["mirrors"])
    low,high=verts.min(axis=0),verts.max(axis=0)
    center=(low+high)/2
    scale=min((x1-x0-58)/(high-low)[0],(y1-y0-40)/(high-low)[1])
    def plan(xy):
        return (round((x0+x1)/2+(xy[0]-center[0])*scale),round((y0+y1)/2-(xy[1]-center[1])*scale))
    vp=[plan(p) for p in verts]
    d.line([*vp,vp[0]],fill="#bdd9ca",width=2)
    for i,letter in enumerate("ABC"):
        a,b=vp[i],vp[(i+1)%3]
        mid=((a[0]+b[0])//2,(a[1]+b[1])//2)
        d.text(mid,letter,font=font(14),fill="#d7e6d2",anchor="mm",stroke_width=3,stroke_fill="#173843")
    for i,r in enumerate(rays):
        paint=PAINT[i]; n=str(i+1)
        px,py=r["pixel"]
        x=round(left+(px+.5)*sw/w);y=round(top+(py+.5)*sh/h)
        d.ellipse((x-9,y-9,x+9,y+9),outline="#173843",width=4)
        d.ellipse((x-9,y-9,x+9,y+9),outline=paint,width=2)
        lx=x+12 if x<left+sw-30 else x-26
        ly=min(max(top+9,y-10),top+sh-19)
        d.text((lx,ly),n,font=font(18),fill=paint,stroke_width=2,stroke_fill="#173843",anchor="lt")
        points=[plan(r["origin_xyz"]),*[plan(e["xyz"]) for e in r["mirrors"]],plan(r["hit_xyz"])]
        if len(points)>1:
            d.line(points,fill=paint,width=2)
        for x,y in points[1:-1]:
            d.ellipse((x-3,y-3,x+3,y+3),fill=paint)
        x,y=points[0];d.rectangle((x-3,y-3,x+3,y+3),fill=PAPER)
        x,y=points[-1];d.ellipse((x-5,y-5,x+5,y+5),outline=paint,width=2)
        y=451+i*38
        d.rectangle((610,y,630,y+20),fill=paint,outline=INK)
        d.text((620,y+10),n,font=font(13),fill=INK,anchor="mm")
        word="".join(e["mirror"] for e in r["mirrors"])
        # The JSON retains every wall if the full sequence is wider than a caption.
        word=word if len(word)<=15 else word[:12]+"..."
        label(641,y+1,f"{r['object'].upper()}  /  {r['reflection_order']} reflections  /  {word or 'direct'}",15)
    if not rays:
        label(608,453,"No ordinary stage hit in this field.")
    elif len(rays)==1:
        label(608,500,"Only one visible order for this subject.",14)
    else:
        gap=math.dist(rays[0]["hit_xyz"],rays[1]["hit_xyz"])
        label(608,537,f"Distance between stage hits   {gap:.4f} units",15)
    d.line((28,559,1003,559),fill=INK)
    label(28,570,"1 / 2   sampled pixels",13)
    label(608,570,"Square = camera    /    Ring = stage hit",13)
    return board
