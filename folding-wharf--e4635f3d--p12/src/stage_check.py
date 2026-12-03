"""Independent optical read-back of the final PDF using Poppler and Tesseract.

No imports from the renderer or authoring code. Coordinate measurements follow
the cut and stage dimensions on the printed edition.
"""
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"proof"
PX=4
ORIGIN=(114,128)
CARD=(0,0,960,576)
WINDOW=(16,24,944,552)
RAIL=24
CLOTH=(35,61,73)
PAPER=(245,237,219)
DARK=(25,44,57)


def prog(name):
    path=shutil.which(name)
    if not path:
        raise SystemExit(f"Install {name} to repeat the independent optical check.")
    return path


def version(cmd):
    proc=subprocess.run(cmd,capture_output=True,text=True,check=True)
    return (proc.stdout+proc.stderr).splitlines()[0]


def plate(path):
    with Image.open(path) as im:
        x,y=ORIGIN
        return im.convert("RGB").crop((x,y,x+CARD[2],y+CARD[3]))


def occlude(img):
    out=img.copy()
    out.paste(CLOTH,(0,0,960,RAIL))
    out.paste(CLOTH,(0,576-RAIL,960,576))
    return out


def tag(c):
    return c.crop((205*PX,10*PX,228*PX,27*PX))


def read_id(image,engine):
    buf=io.BytesIO()
    image.save(buf,format="PNG")
    res=subprocess.run([engine,"stdin","stdout","--psm","7","-c","tessedit_char_whitelist=0123456789"],
                       input=buf.getvalue(),capture_output=True,check=True)
    value=res.stdout.decode().strip()
    assert value in ("01","02","03","04","05","06"),f"Unreadable physical card ID: {value!r}"
    return int(value)


def visible_dark(c):
    return sum(max(c.getpixel((x,y)))<115 for y in range(c.height) for x in range(c.width))


def write(img,xy,s,size=16):
    ImageDraw.Draw(img).text(xy,s,fill=DARK,font=ImageFont.load_default(size=size))


def make_stage_proof(backs,ids):
    sheet=Image.new("RGB",(980,905),PAPER)
    write(sheet,(20,16),"ACTOR SIDE   /   RAILS IN PLACE",28)
    write(sheet,(20,57),"Six trimmed cards. The two actual 6 mm overlaps are simulated in blue.",17)
    for i,b in enumerate(backs):
        target=(18+(i%2)*478,95+(i//2)*125)
        crop=b.crop((0,0,960,125)).resize((463,60),Image.Resampling.LANCZOS)
        sheet.paste(crop,target)
        write(sheet,(target[0],target[1]+69),f"Physical {ids[i]:02d}    |    Cue {(ids[i]%6)+1:02d}",16)
    write(sheet,(20,472),"FULL ACTOR VIEW   /   PHYSICAL 02, SCENE 03",20)
    view=backs[1].resize((622,373),Image.Resampling.LANCZOS)
    sheet.paste(view,(20,511))
    for j,line in enumerate(("Shuffle: 01 03 02 04 05 06","2nd turn: expected 02, saw 03","Cover the audience window.",
                             "Read the six rear ID panels.","Restore: 01 02 03 04 05 06","Turn all six once under cover.",
                             "Front 01; rear 06. Uncover.")):
        write(sheet,(660,533+39*j),line,17)
    sheet.save(OUT/"actor-rails.jpg",quality=91)


def frame(old,new,d):
    px=round(d*PX)
    out=new.copy()
    if px<960:
        out.paste(old.crop((0,0,960-px,576)),(px,0))
    return out.crop(WINDOW)


def proof_blind(fronts):
    # First-look sheet contains no text, arrows or printed answer.
    images=[frame(fronts[1],fronts[2],v) for v in (98,100,102)]
    images.extend((fronts[1].crop(WINDOW),fronts[2].crop(WINDOW),
                   frame(fronts[2],fronts[3],120)))
    sheet=Image.new("RGB",(978,862),PAPER)
    for i,img in enumerate(images):
        x=14+(i%2)*480;y=14+(i//2)*282
        sheet.paste(img.resize((466,265),Image.Resampling.LANCZOS),(x,y))
    sheet.save(OUT/"first-look.jpg",quality=92)
    # This second wordless strip shows the actual reveal in reading order.
    # Registration offsets belong on a separate proof, not in a narrative.
    sequence=[fronts[0].crop(WINDOW),fronts[1].crop(WINDOW),
              frame(fronts[1],fronts[2],55),frame(fronts[1],fronts[2],100),
              fronts[2].crop(WINDOW),frame(fronts[2],fronts[3],120),
              fronts[3].crop(WINDOW),fronts[5].crop(WINDOW)]
    strip=Image.new("RGB",(978,1148),PAPER)
    for i,img in enumerate(sequence):
        x=14+(i%2)*480;y=14+(i//2)*282
        strip.paste(img.resize((466,265),Image.Resampling.LANCZOS),(x,y))
    strip.save(OUT/"story-without-captions.jpg",quality=92)


def water_and_face(fronts):
    # Flood a near-water-colour mask in the displayed frame. Checking a
    # two-dimensional connected surface catches a thin line that merely hits
    # the seam: the largest patch must spread across it and cover 150 mm².
    measures=[]
    water=((118,169,176),(206,228,213),(246,228,183))
    for d in (98,100,102):
        picture=frame(fronts[1],fronts[2],d)
        bounds=((d-4-22)*PX,(100-6)*PX,(d-4+46)*PX,(118-6)*PX)
        patch=picture.crop(bounds)
        mask=Image.new("L",patch.size,0)
        for j in range(patch.height):
            for i in range(patch.width):
                color=patch.getpixel((i,j))
                if any(max(abs(a-b) for a,b in zip(color,target))<25 for target in water):
                    mask.putpixel((i,j),255)
        # Start at the water immediately to the right of the physical edge.
        seed=(23*PX,10*PX)
        assert mask.getpixel(seed)==255
        ImageDraw.floodfill(mask,seed,128)
        region=mask.point(lambda v:255 if v==128 else 0)
        extent=region.getbbox()
        area=region.histogram()[255]/(PX*PX)
        assert extent[0]<12*PX and extent[2]>37*PX and area>150
        measures.append(dict(pull_mm=d,connected_area_mm2=area,
                             inspected_water_width_mm=(extent[2]-extent[0])/PX))
    # The eye/face location was independently read on the fourth printed
    # card. Count gold face pixels actually exposed from that card in-frame.
    exposure=[]
    face_color=(244,190,103)
    for d in (85,100,118,120,122,130,148,160,240):
        pic=frame(fronts[2],fronts[3],d)
        count=0
        for y in range(45*PX,62*PX):
            for x in range(148*PX,min(167,d)*PX):
                source=fronts[3].getpixel((x,y))
                if max(abs(a-b) for a,b in zip(source,face_color))<24:
                    assert pic.getpixel((x-16,y-24))==source
                    count+=1
        exposure.append(dict(pull_mm=d,exposed_face_pixels=count))
    assert exposure[3]["exposed_face_pixels"]==0 and exposure[-2]["exposed_face_pixels"]>0
    return measures,exposure


def check(pdf):
    raster=prog("pdftoppm");ocr=prog("tesseract")
    with tempfile.TemporaryDirectory(prefix="platform-stage-") as td:
        base=Path(td)
        subprocess.run([raster,"-r","101.6","-png",str(pdf),str(base/"p")],check=True)
        pages=sorted(base.glob("p-*.png"))
        assert len(pages)==14
        fronts=[plate(pages[i]) for i in range(0,12,2)]
        backs=[plate(pages[i]) for i in range(1,12,2)]
        mounted=[occlude(b) for b in backs]
        ids=[read_id(tag(b),ocr) for b in mounted]
        assert ids==[1,2,3,4,5,6]
        overlap=[]
        for b,m in zip(backs,mounted):
            assert ImageChops.difference(tag(b),tag(m)).getbbox() is None
            overlap.append(dict(dark_before=visible_dark(tag(b)),dark_after=visible_dark(tag(m))))
        # Deliberately interchange the physical 2nd and 3rd cards. From here on,
        # compare and sort only numbers read from mounted pixels.
        wrong=[mounted[i] for i in [0,2,1,3,4,5]]
        seen=[]
        for _ in range(6):
            wrong.append(wrong.pop(0))
            seen.append(read_id(tag(wrong[-1]),ocr))
        bad=next(i for i,v in enumerate(seen,1) if v!=i)
        assert bad==2 and seen==[1,3,2,4,5,6]
        restored=sorted(wrong,key=lambda b:read_id(tag(b),ocr))
        sequence=[]
        for _ in range(6):
            restored.append(restored.pop(0))
            sequence.append(read_id(tag(restored[-1]),ocr))
        assert sequence==ids and read_id(tag(restored[-1]),ocr)==6
        make_stage_proof(mounted,ids)
        proof_blind(fronts)
        water,exposed_face=water_and_face(fronts)
    data=dict(edition_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
              rasterizer=version([raster,"-v"]),ocr=version([ocr,"--version"]),dpi=101.6,
              rail_overlap_per_edge_mm=6,ocr_ids_behind_rails=ids,physical_id_ink=overlap,
              wrong_deck_as_read=seen,first_mismatch_turn=bad,restored_as_read=sequence,
              opening_back_after_recovery=6,water_continuity=water,face_exposure=exposed_face,physical_trial=False)
    (OUT/"stage-check.json").write_text(json.dumps(data,indent=2)+"\n")
    print(f"IDs through rails: {ids}; swap seen on turn {bad}; restored {sequence} and rear 06.")


if __name__=="__main__":
    check(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/"edition"/"half-platform.pdf")
