#!/usr/bin/env python3
"""Burr Field · a scriptable mezzotint press."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont, __version__ as pillow_version
from plate import burnish, impression, path_mask, rock
from subjects import SUBJECTS, make_subject
from comparison import compare

SCORES = Path(__file__).with_name("scores")
PAPER = (244,238,224)
TYPE = (47,47,42)
OCHRE = (129,76,48)

def number(value, low, high, label):
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError(f"{label} must be between {low} and {high}")
    return value

def require_label(value, label):
    if not isinstance(value,str) or not value.strip() or len(value)>80 or not value.isprintable():
        raise ValueError(f"{label} requires 1–80 printable characters")
    return value

def resolve(name):
    local = Path(name)
    if local.is_file():
        return local.resolve()
    if name in SUBJECTS:
        return (SCORES / f"{name}.json").resolve()
    raise ValueError(f"unknown score {name!r}, use a path or run 'list'")

def check_score(score):
    if not isinstance(score,dict) or score.get("version") != 1:
        raise ValueError("expected score version 1")
    require_label(score.get("title"),"title")
    if score.get("subject") not in [*SUBJECTS,"blank"]:
        raise ValueError("subject must be beacon, moth, honesty or blank")
    angles = score.get("angles")
    if not isinstance(angles,list) or not 1<=len(angles)<=32:
        raise ValueError("angles requires 1–32 rocker angles in degrees")
    for angle in angles:
        number(angle,-360,360,"angle")
    steps = score.get("states")
    if not isinstance(steps,list) or len(steps)>11:
        raise ValueError("states must be an array of up to 11 burnishing states")
    for state in steps:
        if not isinstance(state,dict):
            raise ValueError("each state must be an object")
        require_label(state.get("name"),"state name")
        ops = state.get("tools")
        if not isinstance(ops,list) or not 1<=len(ops)<=32:
            raise ValueError("each state requires 1–32 tools")
        for op in ops:
            if not isinstance(op,dict):
                raise ValueError("each tool must be an object")
            number(op.get("pressure",1),0,1,"pressure")
            kinds = [key for key in ("field","path","image") if key in op]
            if len(kinds)!=1:
                raise ValueError("a tool needs exactly one field, image or path")
            if "path" in op:
                points = op["path"]
                if not isinstance(points,list) or not 2<=len(points)<=4096:
                    raise ValueError("path requires 2–4096 normalized points")
                for point in points:
                    if not isinstance(point,list) or len(point)!=2:
                        raise ValueError("path point must be [x,y]")
                    for value in point:
                        number(value,0,1,"path coordinate")
                number(op.get("radius"),.0001,.5,"radius")
                number(op.get("feather",0),0,.2,"feather")
            else:
                key=kinds[0]
                if not isinstance(op[key],str) or not op[key].strip():
                    raise ValueError(f"{key} must be a nonempty string")
    for key in ("font", "font_license"):
        if key in score and (not isinstance(score[key], str) or not score[key].strip()):
            raise ValueError(f"{key} must be a nonempty file path")
    if "font_license" in score and "font" not in score:
        raise ValueError("font_license requires a font file")
    return score

def load_mask(op, fields, size, folder):
    if "field" in op:
        if op["field"] not in fields:
            raise ValueError(f"unknown field {op['field']!r} for this subject")
        return fields[op["field"]]
    if "path" in op:
        return path_mask(size,op["path"],op["radius"],op.get("feather",0))
    with Image.open(folder/op["image"]) as source:
        if source.mode not in ("1","L"):
            raise ValueError("image masks require grayscale (L) or bilevel (1) pixels")
        mask = source.convert("L").resize(size,Image.Resampling.BILINEAR)
        return np.asarray(mask,dtype="f")/255

def pull_states(score,folder,width,seed):
    burr,fibre = rock(width,seed,score["angles"])
    yield "Rocked ground", impression(burr,fibre)
    fields = {} if score["subject"]=="blank" else make_subject(score["subject"],width,seed)
    size = (width,burr.shape[0])
    for state in score["states"]:
        for op in state["tools"]:
            mask=load_mask(op,fields,size,folder)
            burr=burnish(burr,mask,op.get("pressure",1))
        yield state["name"],impression(burr,fibre)

def roman(index):
    return ["0","I","II","III","IV","V","VI","VII","VIII","IX","X","XI"][index]

def font(size, face=None):
    size = max(9, round(size))
    return ImageFont.truetype(str(face), size) if face else ImageFont.load_default(size=size)

def label_face(score, base):
    face = base / score["font"] if score.get("font") else None
    check = font(40, face)
    missing = check.getmask(chr(0x10FFFF))
    sentinel = (missing.size, bytes(missing))
    labels = [score["title"], *(state["name"] for state in score["states"])]
    for letter in sorted(set("".join(labels))):
        if letter.isspace():
            continue
        glyph = check.getmask(letter)
        if (glyph.size, bytes(glyph)) == sentinel:
            raise ValueError(f"font lacks {letter!r} (U+{ord(letter):04X}); set the score's font to a covering TTF/OTF")
    return face

def card(image,title,name,index,seed,face=None):
    w,h=image.size
    margin=max(20,round(w*.075))
    bottom=max(55,round(w*.14))
    card=Image.new("RGB",(w+margin*2,h+margin+bottom),PAPER)
    d=ImageDraw.Draw(card)
    # A shallow embossed plate mark, with a dark upper lip and a light lower lip.
    d.rectangle((margin-3,margin-3,margin+w+2,margin+h+2),outline=(191,183,164),width=1)
    d.line((margin-1,margin+h+1,margin+w+1,margin+h+1),fill=(255,250,236))
    card.paste(image,(margin,margin))
    baseline=margin+h+round(bottom*.29)
    # Keep long custom titles outside the edition number at small sizes.
    title_size=max(11,round(w*.033))
    edition=f"BF  /  {seed:06d}"
    tag=font(w*.0165,face)
    max_title_width=w-d.textlength(edition,font=tag)-12
    title_font=font(title_size,face)
    while title_size>9 and d.textlength(title,font=title_font)>max_title_width:
        title_size-=1
        title_font=font(title_size,face)
    title=ellipsize(d,title,title_font,max_title_width)
    d.text((margin,baseline),title,font=title_font,fill=TYPE)
    d.text((margin+w,baseline),edition,font=tag,fill=OCHRE,anchor="rt")
    caption=ellipsize(d,f"STATE {roman(index)}   /   {name}",tag,w)
    d.text((margin,baseline+title_size+4),caption,font=tag,fill=OCHRE)
    return card

def ellipsize(draw,label,typeface,limit):
    if draw.textlength(label,font=typeface)<=limit:
        return label
    while label and draw.textlength(label+"…",font=typeface)>limit:
        label=label[:-1]
    return label+"…"

def catalogue(thumbs,title,seed,face=None):
    left=34
    col=390
    gap=22
    row=round(col*.72)+50
    sheet=Image.new("RGB",(2*left+2*col+gap,116+row*((len(thumbs)+1)//2)+12),PAPER)
    d=ImageDraw.Draw(sheet)
    d.text((left,22),"BURR FIELD     /     STATE REGISTER",font=font(14),fill=OCHRE)
    d.text((left,47),ellipsize(d,title,font(30,face),570),font=font(30,face),fill=TYPE)
    d.text((sheet.width-left,57),f"PLATE   {seed:06d}",font=font(14),fill=TYPE,anchor="rt")
    d.line((left,92,sheet.width-left,92),fill=(168,157,139))
    for i,(name,image) in enumerate(thumbs):
        x=left+(i%2)*(col+gap)
        y=111+(i//2)*row
        sheet.paste(image,(x,y))
        label=ellipsize(d,f"{roman(i)}    {name}",font(15,face),col)
        d.text((x,y+image.height+9),label,font=font(15,face),fill=TYPE)
    return sheet

def archive_score(score,base,dest):
    """Make an edition movable, even when its source score uses local mask images."""
    copy=json.loads(json.dumps(score))
    if "font" in copy:
        target = dest / "typeface"
        target.mkdir()
        source = base / copy["font"]
        name = "proof-face" + source.suffix
        shutil.copyfile(source, target / name)
        copy["font"] = f"typeface/{name}"
        if "font_license" in copy:
            shutil.copyfile(base / copy["font_license"], target / "LICENSE.txt")
            copy["font_license"] = "typeface/LICENSE.txt"
    assets={}
    for step in copy["states"]:
        for tool in step["tools"]:
            if "image" not in tool:
                continue
            path=(base/tool["image"]).resolve()
            if path not in assets:
                relative=f"masks/{len(assets)+1:02d}.png"
                (dest/"masks").mkdir(exist_ok=True)
                with Image.open(path) as mask:
                    if mask.mode not in ("1","L"):
                        raise ValueError("image masks require grayscale (L) or bilevel (1) pixels")
                    mask.convert("L").save(dest/relative)
                assets[path]=relative
            tool["image"]=assets[path]
    (dest/"score.json").write_text(json.dumps(copy,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

def edition(score,base,dest,width,seed,dpi):
    if dest.exists():
        raise ValueError(f"destination exists: {dest}")
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(dir=dest.parent,prefix=".burr-field-"))
    try:
        archive_score(score,base,stage)
        # Use the archived inputs when rendering so every proof describes that exact copy.
        saved=json.loads((stage/"score.json").read_text(encoding="utf-8"))
        face=label_face(saved,stage)
        state_rows=[]
        thumbs=[]
        for index,(name,image) in enumerate(pull_states(saved,stage,width,seed)):
            filename=f"proof-{index:02d}.png"
            framed=card(image,score["title"],name,index,seed,face)
            framed.save(stage/filename,dpi=(dpi,dpi))
            thumbs.append((name,image.resize((390,281),Image.Resampling.LANCZOS)))
            state_rows.append({"index":index,"name":name,"file":filename,
                               "plate_rgb_sha256":hashlib.sha256(image.tobytes()).hexdigest(),
                               "mean_luminance":round(float(np.asarray(image.convert("L")).mean()),4)})
        catalogue(thumbs,score["title"],seed,face).save(stage/"register.png",dpi=(dpi,dpi))
        manifest={"format":1,"score":"score.json","seed":seed,"plate_width_px":width,
                  "plate_height_px":round(width*.72),"dpi":dpi,"numpy":np.__version__,
                  "pillow":pillow_version,"states":state_rows}
        (stage/"edition.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
        stage.rename(dest)
    finally:
        if stage.exists():
            shutil.rmtree(stage)

def run(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest="command",required=True)
    cmds.add_parser("list",help="list authored plates")
    diff=cmds.add_parser("compare",help="measure tonal changes in two archived proofs")
    diff.add_argument("edition",type=Path)
    diff.add_argument("--from-state",type=int,required=True)
    diff.add_argument("--to-state",type=int,required=True)
    diff.add_argument("--threshold",type=int,default=8,help="minimum 8-bit gray-level gain")
    diff.add_argument("--at",type=float,nargs=2,metavar=("X","Y"),default=(.5,.5),help="normalized detail center")
    diff.add_argument("-o","--output",type=Path,required=True)
    for name,help_text in [("pull","print one mounted proof"),("edition","print the full state series")]:
        cmd=cmds.add_parser(name,help=help_text)
        cmd.add_argument("score",help="builtin subject or score JSON path")
        cmd.add_argument("-o","--output",required=True,type=Path)
        cmd.add_argument("--seed",type=int,default=47)
        cmd.add_argument("--width",type=int,default=900,help="plate width, 240–1800 pixels")
        cmd.add_argument("--dpi",type=int,default=300,help="print resolution tag, 72–1200")
        if name=="pull":
            cmd.add_argument("--state",default="last",help="zero-based state index, or last")
    args=parser.parse_args(argv)
    if args.command=="list":
        for name in SUBJECTS:
            score=json.loads(resolve(name).read_text(encoding="utf-8"))
            print(f"{name:9} {score['title']}")
        return
    try:
        if args.command=="compare":
            try:
                compare(args.edition,args.from_state,args.to_state,args.threshold,args.output,args.at)
            except (KeyError, IndexError) as err:
                raise ValueError(f"invalid edition manifest: {err}") from err
            print(args.output)
            return
        number(args.seed,0,2**32-1,"seed")
        number(args.width,240,1800,"width")
        number(args.dpi,72,1200,"dpi")
        path=resolve(args.score)
        score=check_score(json.loads(path.read_text(encoding="utf-8")))
        if args.command=="edition":
            edition(score,path.parent,args.output,args.width,args.seed,args.dpi)
        else:
            face=label_face(score,path.parent)
            last=len(score["states"])
            index=last if args.state=="last" else int(args.state)
            number(index,0,last,"state")
            for current,(name,plate) in enumerate(pull_states(score,path.parent,args.width,args.seed)):
                if current==index:
                    args.output.parent.mkdir(parents=True,exist_ok=True)
                    with args.output.open("xb") as output:
                        card(plate,score["title"],name,index,args.seed,face).save(output,"PNG",dpi=(args.dpi,args.dpi))
                    break
        print(args.output)
    except (OSError, ValueError, TypeError, Image.DecompressionBombError) as err:
        parser.exit(2,f"burr: {err}\n")

if __name__=="__main__":
    run()
