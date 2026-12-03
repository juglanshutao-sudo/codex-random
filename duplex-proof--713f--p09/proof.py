"""Generate paired card sheets and a four-corner printer profile. See --help."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import tempfile

from PIL import Image, ImageOps
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from registration import W,H,CW,CH,TARGETS,fit,reflect,rigid,compensate,back_slot,slot_origin
from plates import calibration,deck_pdf,make_pdf,page,ink,label,poly,BLACK,GREEN,ORANGE,MUTED

IDENTITY = (0.,0.,0.)
TOL = .3


def read(path):
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return obj


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def check_edge(edge):
    if edge not in ("long","short"):
        raise ValueError("edge must be long or short")


def profile(data):
    edge = data.get("edge")
    check_edge(edge)
    if data.get("purpose","baseline") != "baseline":
        raise ValueError("a verification sheet measures remaining error; use baseline observations to fit")
    source = data.get("source")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("name the printer, media and settings, or identify the digital fixture in source")
    offsets = data.get("offsets_mm")
    if not isinstance(offsets, dict):
        raise ValueError("expected offsets_mm with four measured targets")
    transform,res = fit(offsets)
    if abs(transform[2]) > 3 or max(abs(x) for x in transform[:2]) > 10:
        raise ValueError("motion exceeds small-offset range (10 mm, 3 degrees); check scale, dots and flip")
    norms = [math.hypot(*v) for v in res.values()]
    return {"format":"duplex-proof/profile-1","paper_mm":[W,H],"edge":edge,"source":source,
            "offsets_mm":offsets,"center_motion_dx_dy_mm_clockwise_deg":transform,
            "residual_observed_minus_fitted_mm":res,
            "rms_residual_mm":math.sqrt(sum(n*n for n in norms)/4),
            "max_residual_mm":max(norms),"inspection_threshold_mm":TOL,
            "inspection_required":max(norms)>TOL}


def use_profile(path, edge):
    if not path:
        return None, IDENTITY
    stored = read(path)
    if stored.get("format") != "duplex-proof/profile-1" or stored.get("paper_mm") != [W,H]:
        raise ValueError("expected an A4 duplex-proof/profile-1 file")
    if stored.get("edge") != edge:
        raise ValueError("profile flip does not match output flip; measure this configuration")
    verified = profile(stored)
    return verified, verified["center_motion_dx_dy_mm_clockwise_deg"]


def printable(s, maximum):
    return isinstance(s,str) and s.strip() == s and bool(s) and all(32 <= ord(c) < 127 for c in s) and len(s) <= maximum


def load_art(filename, base, cache):
    if not isinstance(filename,str) or not filename.strip():
        raise ValueError("image path must be a nonempty filename")
    path=(base/filename).resolve()
    if path not in cache:
        try:
            with Image.open(path) as img:
                if img.format not in ("PNG","JPEG") or getattr(img,"n_frames",1)!=1:
                    raise ValueError("use a single-frame PNG or JPEG")
                if img.width*img.height>32_000_000:
                    raise ValueError("image exceeds 32 megapixels")
                oriented=ImageOps.exif_transpose(img)
                alpha="A" in oriented.getbands() or "transparency" in oriented.info
                cache[path]=ImageReader(oriented.convert("RGBA" if alpha else "RGB"))
        except (OSError,ValueError,Image.DecompressionBombError) as err:
            raise ValueError(f"image {filename}: {err}") from err
    return cache[path]


def expand(data, base):
    title = data.get("title")
    if not printable(title,60) or stringWidth(title, "Helvetica-Bold",3.4)>132:
        raise ValueError("title must fit the header in printable ASCII (up to 60 characters)")
    records = data.get("cards")
    if not isinstance(records,list) or not records:
        raise ValueError("cards must be a nonempty array")
    ids, cards, image_cache = set(), [], {}
    for i,record in enumerate(records,1):
        if not isinstance(record,dict):
            raise ValueError(f"card {i} must be an object")
        tag = record.get("id")
        if not isinstance(tag,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,12}",tag) or tag in ids:
            raise ValueError(f"card {i}: duplicate or invalid id")
        ids.add(tag)
        for field in ("front","back"):
            image_field=field+"_image"
            if image_field in record:
                record[image_field]=load_art(record[image_field],base,image_cache)
                continue
            value = record.get(field)
            if not printable(value,40) or stringWidth(value,"Times-Bold",5.2) > CW-8:
                raise ValueError(f"{tag}: {field} must fit in 54 mm in printable ASCII")
        if all(name in record for name in ("front_image","back_image")):
            record.setdefault("ink","#000000")
            record.setdefault("motif",1)
        if not isinstance(record.get("ink"),str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}",record["ink"]):
            raise ValueError(f"{tag}: ink must be #RRGGBB")
        if type(record.get("motif")) is not int or not 1<=record["motif"]<=99:
            raise ValueError(f"{tag}: motif must be an integer from 1 to 99")
        count = record.get("copies",1)
        if type(count) is not int or not 1<=count<=999 or len(cards)+count > 999:
            raise ValueError(f"{tag}: maximum 999 cards in the job; positive integer copies required")
        cards.extend([record]*count)
    return title,[cards[i:i+9]+[None]*max(0,9-len(cards[i:i+9])) for i in range(0,len(cards),9)]


def corners(slot):
    x,y = slot_origin(slot)
    return [(x,y),(x+CW,y),(x+CW,y+CH),(x,y+CH)]


def preflight(sheets, edge, transform):
    records = []
    for n,cards in enumerate(sheets,1):
        for j,card in enumerate(cards):
            k = back_slot(j,edge)
            record = dict(sheet=n,front_slot=j+1,back_slot=k+1,card_id=card["id"] if card else None)
            if card:
                nominal = corners(k)
                corrected = [compensate(p,edge,transform) for p in nominal]
                if any(x<0 or x>W or y<0 or y>H for x,y in corrected):
                    raise ValueError(f"sheet {n} back slot {k+1} would leave the paper after compensation")
                reflected = [reflect(p,edge) for p in nominal]
                before = [rigid(p,*transform) for p in reflected]
                after = [rigid(reflect(p,edge),*transform) for p in corrected]
                record.update(back_pdf_corners_mm=corrected,front_visible_nominal_mm=reflected,
                              predicted_before_mm=before,predicted_after_mm=after,
                              max_before_mm=max(map(math.dist,reflected,before)),
                              max_after_mm=max(map(math.dist,reflected,after)))
            records.append(record)
    return records


def overlay(path, rows, edge, prof):
    c = make_pdf(path,"Through-sheet geometry proof")
    for i in range(0,len(rows),9):
        block = rows[i:i+9]
        page(c)
        label(c,12,16,"DUPLEX PROOF     /     THROUGH-SHEET VIEW",3.4,"Courier-Bold",GREEN)
        label(c,12,29,"Pairing & registration",8.5,"Times-Bold")
        label(c,12,38,f"Sheet {block[0]['sheet']}   |   A4 portrait   |   {edge}-edge flip   |   front view",3.5)
        label(c,12,46,"Black: front trim.  Orange dashed: before.  Green: after modeled correction.",3)
        c.saveState()
        c.translate(10,52)
        c.scale(.65,.65)
        for row in block:
            if not row["card_id"]:
                continue
            coords = corners(row["front_slot"]-1)
            for shape,color,dash,width in [(coords,BLACK,[],1.0),(row["predicted_before_mm"],ORANGE,[2,1],.55),
                                          (row["predicted_after_mm"],GREEN,[],.28)]:
                ink(c,color)
                c.setDash(dash)
                c.setLineWidth(width)
                poly(c,shape,True)
            label(c,coords[0][0]+4,coords[0][1]+10,row["card_id"],4.8,"Courier-Bold")
        c.restoreState()
        label(c,152,64,"FRONT > BACK",3.3,"Courier-Bold")
        for i,row in enumerate(block):
            label(c,152,73+i*7,f"{row['front_slot']} > {row['back_slot']}   {row['card_id'] or '(empty)'}",3.0,"Courier")
        label(c,12,244,"Largest recorded four-corner residual",3.5,"Helvetica-Bold")
        if prof:
            label(c,12,254,f"{prof['max_residual_mm']:.3f} mm   /   RMS {prof['rms_residual_mm']:.3f} mm",4,"Courier")
            label(c,12,262,("Inspect non-rigid error before cutting." if prof["inspection_required"] else
                             "Verify residual on a fresh sheet before cutting."),3.4)
        else:
            label(c,12,254,"Unmeasured. Identity transform applied.",4,"Courier")
        label(c,12,277,"Predictions assume repeatable rigid feed. This page is for inspection only.",3.1,"Helvetica-Oblique")
        c.showPage()
    c.save()


def build(args):
    if args.cmd=="fit":
        result = profile(read(args.measurements))
        with tempfile.NamedTemporaryFile(dir=args.out.parent,delete=False) as f:
            tmp=Path(f.name)
        try:
            save(tmp,result)
            # Publish the fully written inode only if the destination name is free.
            # This also protects the input, symlinks and concurrent first writers.
            try:
                os.link(tmp,args.out)
            except FileExistsError:
                raise ValueError(f"output already exists: {args.out}; choose a new filename") from None
        finally:
            tmp.unlink(missing_ok=True)
        return
    prof,transform = use_profile(args.profile,args.edge)
    if args.out.exists():
        raise ValueError(f"output directory already exists: {args.out}; choose a new directory")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        out = Path(temp)/"job"
        out.mkdir()
        if args.cmd=="targets":
            calibration(out/"targets.pdf",args.edge,transform if prof else None)
            save(out/"readings.json",{"edge":args.edge,"purpose":"verification" if prof else "baseline",
                "source":"","offsets_mm":{tag:[None,None] for tag in TARGETS}})
        else:
            title,sheets = expand(read(args.deck),args.deck.parent)
            rows=preflight(sheets,args.edge,transform)
            deck_pdf(out/"cards.pdf",title,sheets,args.edge,transform)
            overlay(out/"overlay.pdf",rows,args.edge,prof)
            save(out/"report.json",{"paper_mm":[W,H],"card_mm":[CW,CH],"edge":args.edge,"profile":prof,
                 "physical_output_verified":False,"slots":rows})
        out.rename(args.out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="cmd",required=True)
    for name in ("targets","fit","deck"):
        sub=commands.add_parser(name)
        if name=="fit":
            sub.add_argument("measurements",type=Path)
        else:
            if name=="deck":
                sub.add_argument("deck",type=Path)
            sub.add_argument("--edge",choices=["long","short"],required=True)
            sub.add_argument("--profile",type=Path)
        sub.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    try:
        build(args)
    except (ValueError,OSError) as e:
        parser.exit(2,f"duplex-proof: {e}\n")


if __name__=="__main__":
    main()
