"""Read the distributed PDF back to pixels. Keep calculations independent of the artwork."""
import hashlib
import json
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "edition" / "half-platform.pdf"
PROOF = ROOT / "proof"
S = 4  # exactly four pixels per printed millimetre
MM = 72/25.4
STOPS = [70, 100, 120, 156]
SEAM_Y = [32, 108, 73, 108]
EXPECTED = [
    ("关灯的人",34,3),("雨的字迹",36,4),("谁握住了伞",48,6),
    ("最后一位旅客",48,5),("一格写不下",37,0),("还有半张月台",37,0)
]
WINDOW = (4*S,6*S,236*S,138*S)
FULL = (0,0,240*S,144*S)
BG = "#f5eddb"
DARK = "#233d49"
ACCENT = "#a74337"


def snap(page):
    px=page.get_pixmap(matrix=fitz.Matrix(S/MM,S/MM),alpha=False)
    return Image.frombytes("RGB",[px.width,px.height],px.samples)


def card_surface(page):
    a,b=int(28.5*S),32*S
    return snap(page).crop((a,b,a+240*S,b+144*S))


def slide(old,new,mm):
    frame=new.copy()
    d=round(mm*S)
    if d<240*S:
        frame.paste(old.crop((0,0,240*S-d,144*S)),(d,0))
    return frame.crop(WINDOW)


def font(size):
    # Pillow's bundled Aileron face keeps rehearsal sheets portable.
    return ImageFont.load_default(size=size)


def dif(a,b):
    return ImageChops.difference(a,b).getbbox() is not None


def label(draw,xy,content,size=20,ink=DARK):
    draw.text(xy,content,fill=ink,font=font(size))


def rgb_dist(pixel,color):
    return sum((a-b)**2 for a,b in zip(pixel,color))**.5


def has_ink(im,x,y,colors,rx=1.1,ry=1.5):
    box=im.crop((int((x-rx)*S),int((y-ry)*S),int((x+rx)*S)+1,int((y+ry)*S)+1))
    hits=sum(any(rgb_dist(px,c)<35 for c in colors) for px in (box.getpixel((i,j)) for i in range(box.width) for j in range(box.height)))
    return hits


def make_proofs(pdf=PDF):
    PROOF.mkdir(exist_ok=True)
    doc=fitz.open(pdf)
    assert len(doc)==14
    assert all(abs(pg.rect.width-297*MM)<.05 and abs(pg.rect.height-210*MM)<.05 for pg in doc)
    img=[card_surface(doc[2*i]) for i in range(6)]
    back=[card_surface(doc[2*i+1]) for i in range(6)]
    red=[(180,71,64)]
    yellow=[(244,190,103)]
    cream=[(246,228,183)]
    navy=[(25,44,57)]
    pairs=[]
    deck=[1,2,3,4,5,6]
    for num,(title,seconds,hold) in enumerate(EXPECTED,1):
        rear=deck[-1]; assert deck[0]==num
        txt=doc[2*rear-1].get_text()
        assert f"图 {num} 正在窗中" in txt and title in txt and f"本幕 {seconds} 秒" in txt
        assert not dif(slide(img[num-1],img[num%6],0),img[num-1].crop(WINDOW))
        assert not dif(slide(img[num-1],img[num%6],240),img[num%6].crop(WINDOW))
        pairs.append(dict(front=num,visible_back=rear,sec=seconds,hold=hold))
        deck.append(deck.pop(0))
    assert deck==list(range(1,7)) and sum(row["sec"] for row in pairs)==240

    # Front and reverse cut marks mirror exactly about the vertical card axis.
    for k,d in enumerate(STOPS):
        assert has_ink(img[k],240-d,1,yellow)>3 and has_ink(back[k],d,1,red)>3
    # Prove the child's head stays behind the old card at the central stop.
    # Compare cropped PDF pixels at eye level with the full next card.
    peek=slide(img[2],img[3],120)
    face=(int(151*S),int(45*S),int(166*S),int(63*S))
    head_in_window=tuple(v-off for v,off in zip(face,(WINDOW[0],WINDOW[1])*2))
    assert dif(peek.crop(head_in_window),img[3].crop(face))

    sheet=Image.new("RGB",(1028,848),BG); draw=ImageDraw.Draw(sheet)
    label(draw,(24,15),"HALF PLATFORM  /  THE FOUR HOLDS",27)
    label(draw,(24,53),"Audience view. Existing card travels right; the incoming card stays still.",17)
    metrics=[]
    for k,d in enumerate(STOPS):
        x=24+(k%2)*504;y=92+(k//2)*371
        label(draw,(x,y),f"0{k+1} > 0{k+2}     {d} mm     HOLD {EXPECTED[k][2]} s",21)
        pic=slide(img[k],img[k+1],d).resize((478,272),Image.Resampling.LANCZOS)
        sheet.paste(pic,(x,y+36))
        seam=x+int((d-4)*478/232)
        draw.polygon([(seam-5,y+315),(seam+5,y+315),(seam,y+308)],fill=ACCENT)
        label(draw,(x,y+331),["Cord reaches the bell","One continuous wet track","Hand meets the crook","Pencil finds the ledger"][k],17)
        probes=[]
        for off in (-2,0,2):
            test=d+off
            a=img[k+1];b=img[k]
            next_colors=[yellow,cream,yellow,navy+yellow][k]
            old_colors=[yellow,cream,yellow,[ (200,107,81) ]][k]
            # Incoming landmark near the moving seam. The outgoing artwork
            # always begins at its own zero edge, independent of displacement.
            inhits=has_ink(a,test-.9,SEAM_Y[k],next_colors)
            outhits=has_ink(b,.9,SEAM_Y[k],old_colors)
            probes.append(dict(offset_mm=off,incoming_colored_pixels=inhits,outgoing_colored_pixels=outhits))
            assert inhits>0 and outhits>0,(k,off,inhits,outhits)
        metrics.append(dict(pair=[k+1,k+2],pull_mm=d,landmark_y_mm=SEAM_Y[k],pixels=probes))
    sheet.save(PROOF/"four-holds.jpg",quality=90)
    detail=Image.new("RGB",(992,633),BG); ddraw=ImageDraw.Draw(detail)
    label(ddraw,(18,10),"SEAM INSPECTION  /  FOUR TRANSITIONS",25)
    for j,off in enumerate((-2,0,2)):
        label(ddraw,(142+j*282,53),f"{off:+d} mm",20)
    for k,pull in enumerate(STOPS):
        yy=92+k*132
        label(ddraw,(14,yy+39),f"0{k+1} > 0{k+2}",18)
        for j,off in enumerate((-2,0,2)):
            mm=pull+off
            sample=slide(img[k],img[k+1],mm)
            cx=(mm-4)*S;cy=(SEAM_Y[k]-6)*S
            snippet=sample.crop((cx-82,cy-36,cx+82,cy+36)).resize((237,104),Image.Resampling.LANCZOS)
            xx=120+j*281
            detail.paste(snippet,(xx,yy))
            ddraw.polygon([(xx+114,yy+111),(xx+122,yy+111),(xx+118,yy+104)],fill=ACCENT)
    detail.save(PROOF/"registration.jpg",quality=92)
    fronts=Image.new("RGB",(994,601),BG); fd=ImageDraw.Draw(fronts)
    label(fd,(18,12),"HALF PLATFORM  /  SIX PLATES",25)
    for i,frame in enumerate(img):
        x=18+(i%3)*325;y=65+(i//3)*255
        label(fd,(x,y),f"PLATE 0{i+1}",16)
        fronts.paste(frame.crop(WINDOW).resize((308,175),Image.Resampling.LANCZOS),(x,y+29))
    fronts.save(PROOF/"six-plates.jpg",quality=90)

    # A silent accelerated blocking rehearsal. The held scene and moving
    # card are sampled from the same printed surfaces as the static proofs.
    frames=[]; durations=[]
    def add(im,duration):
        frames.append(im.resize((464,264),Image.Resampling.LANCZOS))
        durations.append(duration)
    for i in range(6):
        add(slide(img[i],img[(i+1)%6],0),850 if i<5 else 1450)
        if i==5:
            break
        stops=[STOPS[i],240] if i<len(STOPS) else [240]
        prev=0
        for position in stops:
            for step in range(1,10):
                distance=prev+(position-prev)*step/9
                add(slide(img[i],img[i+1],distance),1050 if position<240 and step==9 else 70)
            prev=position
    add(Image.new("RGB",img[0].crop(WINDOW).size,DARK),420)
    frames[0].save(PROOF/"blocking.webp",save_all=True,append_images=frames[1:],
                   duration=durations,loop=0,lossless=False,quality=86,method=3)
    with Image.open(PROOF/"blocking.webp") as playback:
        assert playback.is_animated and playback.n_frames>=70

    report=dict(edition_sha256=hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),pages=len(doc),scale_pixels_per_mm=S,
                renderer=f"PyMuPDF {fitz.VersionBind}",front_to_back=pairs,closed_deck=deck,exposure_endpoints=12,
                target_seconds=240,contact_probes=metrics,real_print_or_timed_human_rehearsal=False)
    (PROOF/"rehearsal.json").write_text(json.dumps(report,indent=2)+"\n")
    print("Verified 14 pages, 6 rear cues, 12 full-window endpoints, 4 paired stop marks and 12 seam probes.")


if __name__=="__main__":
    make_proofs(Path(sys.argv[1]) if len(sys.argv)>1 else PDF)
