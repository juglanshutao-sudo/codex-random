"""圆镜摹印 · finite-viewpoint cylindrical anamorphosis printmaker."""
import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from optics import PAGES, STATUS, Setup, bilinear, paper_to_screen, screen_to_paper

ROOT = Path(__file__).resolve().parent
WHITE = (255, 255, 255)
# Light paper, dark teal, burnt orange and violet remain separable on the mask.
MASK = [(246,245,233), (37,55,72), (66,110,120), (176,90,60), (112,84,124), (230,174,71)]


def read_source(path):
    with Image.open(path) as original:
        if original.width*original.height > 24_000_000:
            raise ValueError("原图超过 2400 万像素")
        oriented = ImageOps.exif_transpose(original).convert("RGBA")
        base = Image.new("RGBA", oriented.size, WHITE+(255,))
        return np.asarray(Image.alpha_composite(base, oriented).convert("RGB"))


def print_pixels(s, source, dpi):
    h, w = source.shape[:2]
    frame_h = s.frame_width*h/w
    pw, ph = round(s.page_width*dpi/25.4), round(s.page_height*dpi/25.4)
    image = np.full((ph,pw,3), 255, np.uint8)
    columns = (np.arange(pw)+.5)*s.page_width/pw
    for start in range(0,ph,96):
        stop = min(ph,start+96)
        rows = (np.arange(start,stop)[:,None]+.5)*s.page_height/ph
        u,v,on_wall,_ = paper_to_screen(s,columns,rows)
        tx, ty = u/s.frame_width+.5, .5-v/frame_h
        draw = on_wall & s.printable(columns,rows) & (tx>=0) & (tx<1) & (ty>=0) & (ty<1)
        image[start:stop][draw] = bilinear(source,tx[draw]*w-.5,ty[draw]*h-.5)
    return image


def sample_proof(s, source, sheet):
    h,w = source.shape[:2]
    # Aspect-preserving proof, bounded for arbitrary portrait/landscape ratios.
    scale = 620/max(w,h)
    pw,ph = max(1,round(w*scale)),max(1,round(h*scale))
    fx = (np.arange(pw)+.5)/pw
    fy = (np.arange(ph)[:,None]+.5)/ph
    u,v = np.broadcast_arrays((fx-.5)*s.frame_width, (.5-fy)*s.frame_width*h/w)
    x,y,status = screen_to_paper(s,u,v)
    visible = status == 0
    proof = np.full((ph,pw,3), 230, np.uint8)
    # Fine hatch denotes areas with no usable optical path.
    yy,xx = np.indices((ph,pw))
    proof[(xx+yy)%12 < 2] = (178,180,177)
    sh,sw = sheet.shape[:2]
    sampled = bilinear(sheet, x[visible]*sw/s.page_width-.5, y[visible]*sh/s.page_height-.5)
    proof[visible] = sampled
    sx,sy = np.broadcast_arrays(fx*w-.5,fy*h-.5)
    target = bilinear(source,sx[visible],sy[visible])
    local_mean = None
    worst_tile = None
    mean_error = None
    if sampled.size:
        errors = np.abs(sampled.astype(float)-target).mean(axis=1)
        mean_error = float(errors.mean())
        # Preserve small defect signals that whole-frame averaging can hide.
        ids = (yy[visible]*8//ph)*8 + (xx[visible]*8//pw)
        tile_counts = np.bincount(ids,minlength=64)
        sums = np.bincount(ids,weights=errors,minlength=64)
        averages = np.divide(sums,tile_counts,out=np.full(64,-1.),where=tile_counts>0)
        i = int(averages.argmax())
        local_mean = float(averages[i])
        worst_tile = [i%8, i//8]
    counts = {name:int((status==i).sum()) for i,name in enumerate(STATUS)}
    # Independent contact recovery from a sparse array of accepted camera rays.
    select = visible & (xx % 19 == 0) & (yy % 23 == 0)
    gu,gv,valid,_ = paper_to_screen(s,x[select],y[select])
    error = np.hypot(gu-u[select],gv-v[select])
    report = {
        "proof_pixels": [pw,ph], "camera_samples": counts, "visible_fraction": float(visible.mean()),
        "visible_rgb_mean_absolute_error_0_255": mean_error,
        "worst_visible_tile_mae_0_255": local_mean, "worst_tile_xy_8x8": worst_tile,
        "cross_check": {"rays": int(select.sum()), "recovered": int(valid.sum()),
                        "max_screen_residual_mm": float(error.max()) if len(error) else None},
        "mask_rgb": dict(zip(STATUS, MASK))}
    return proof,np.asarray(MASK,np.uint8)[status],report


def draw_plate(path,s,paper):
    w,h=s.page_width,s.page_height
    # ReportLab ships Vera; embed it so print shops need no font substitution.
    for name,file in [("Vera","Vera.ttf"),("Vera-Bold","VeraBd.ttf")]:
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name,file))
    c=canvas.Canvas(str(path),pagesize=(w*mm,h*mm),pageCompression=1,invariant=1)
    c.setTitle("Mirror Annulus | Cylindrical reflection print")
    c.setAuthor("Mirror Annulus")
    c.scale(mm,mm)
    c.drawImage(ImageReader(Image.fromarray(paper)),0,0,w,h)
    dark,green="#1b363a","#48756b"
    c.setFillColor(HexColor(dark))
    c.setFont("Vera-Bold",5.4)
    c.drawString(8,h-10.2,"Mirror Annulus")
    c.setFont("Vera",2.75)
    c.drawString(58,h-9.5,"CYLINDRICAL REFLECTION PRINT")
    c.drawRightString(w-8,h-9.5,f"{w:g} x {h:g} mm   /   PRINT AT 100%")
    c.setStrokeColor(HexColor(green))
    c.setLineWidth(.28)
    c.line(8,h-13,w-8,h-13)
    c.line(8,12.7,w-8,12.7)
    cx,cy,r=s.center_x,h-s.center_y,s.radius
    c.setStrokeColor(HexColor("#79938a"))
    c.setDash(.9,1.15)
    c.circle(cx,cy,r)
    c.setDash()
    c.line(cx-min(4.,r/3),cy,cx+min(4.,r/3),cy)
    c.line(cx,cy-min(4.,r/3),cx,cy+min(4.,r/3))
    if r >= 12:
        c.setFillColor(HexColor(green))
        c.setFont("Vera-Bold",2.4)
        c.drawCentredString(cx,cy+r*.40,"MIRROR BASE")
        c.setFont("Vera",2.5)
        c.drawCentredString(cx,cy-r*.48,f"DIA {2*r:g} mm")
    c.setFillColor(HexColor(dark))
    c.setStrokeColor(HexColor(dark))
    # Side elevation: the verticals denote the actual measurement endpoints.
    c.setFont("Vera-Bold",3.2)
    c.drawString(8,7.0,"VIEW FROM THIS EDGE")
    c.setFont("Vera",2.45)
    c.drawString(8,3.0,"Side view  /  not to scale")
    ax,eye,ground=60.,83.,3.3
    c.line(ax-3,ground,eye+2,ground)
    c.setDash(.65,.55)
    c.line(ax,ground,ax,10.3)
    c.line(eye,ground,eye,10.0)
    c.line(ax+1.5,6.8,eye,10.0)
    c.setDash()
    c.rect(ax-1.5,ground,3.,5.2)
    eye_shape=c.beginPath()
    eye_shape.moveTo(eye-2.2,10.)
    eye_shape.curveTo(eye-1.,11.75,eye+1.,11.75,eye+2.2,10.)
    eye_shape.curveTo(eye+1.,8.25,eye-1.,8.25,eye-2.2,10.)
    c.drawPath(eye_shape,stroke=1)
    c.circle(eye,10.,.55,fill=1,stroke=0)
    c.setFont("Vera-Bold",3.05)
    c.drawString(92,7.1,f"Eye height  {s.eye_height:g} mm")
    c.drawString(157,7.1,f"Mirror height  {s.mirror_height:g} mm")
    c.setFont("Vera",2.85)
    c.drawString(92,3.0,f"From axis  {s.distance:g} mm horizontally")
    c.drawString(157,3.0,f"Aim  {s.aim:g} mm above paper")
    c.line(w-31,7,w-11,7)
    for i in range(5):
        x=w-31+i*5
        c.line(x,7,x,7+(1.5 if i%2==0 else .9))
    c.setFont("Vera",2)
    c.drawCentredString(w-21,3.3,"20 mm")
    c.showPage()
    c.save()


def make(path, dest, setup, dpi):
    if not 72 <= dpi <= 360:
        raise ValueError("输出分辨率须为 72–360 dpi")
    if dest.exists():
        raise ValueError(f"输出路径已存在，请使用新目录：{dest}")
    source = read_source(path)
    sheet = print_pixels(setup,source,dpi)
    proof, mask, measures = sample_proof(setup,source,sheet)
    report = {"schema":2, "model":"finite_eye_ideal_cylindrical_sidewall",
              "source_name":path.name, "source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
              "source_pixels":[source.shape[1],source.shape[0]],
              "setup_mm":asdict(setup), "requested_dpi":dpi,
              "paper_pixels":[sheet.shape[1],sheet.shape[0]], **measures}
    dest.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as scratch:
        bundle = Path(scratch)/"edition"
        bundle.mkdir()
        draw_plate(bundle/"plate.pdf",setup,sheet)
        report["pdf_sha256"] = hashlib.sha256((bundle/"plate.pdf").read_bytes()).hexdigest()
        Image.fromarray(proof).save(bundle/"mirror.png")
        Image.fromarray(mask).save(bundle/"visibility.png")
        (bundle/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        os.rename(bundle,dest)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    images=parser.add_mutually_exclusive_group()
    images.add_argument("--input",type=Path,help="本地 PNG/JPEG 等 Pillow 可读图像")
    images.add_argument("--example",choices=["kingfisher","nautilus"],default="kingfisher",help="原创版画")
    parser.add_argument("--out",type=Path,required=True,help="新建输出目录")
    parser.add_argument("--paper",choices=PAGES,default="a4",help="横向纸张")
    parser.add_argument("--center",type=float,nargs=2,metavar=("X","Y"),help="筒轴离纸左边、上边的毫米数")
    parser.add_argument("--radius",type=float,default=27.,help="圆柱镜外半径 mm")
    parser.add_argument("--mirror-height",type=float,default=82.,help="可用镜面高 mm")
    parser.add_argument("--distance",type=float,default=255.,help="眼睛投影到筒轴的水平距离 mm")
    parser.add_argument("--eye-height",type=float,default=180.,help="眼高 mm")
    parser.add_argument("--aim",type=float,default=32.,help="正前方镜面取景中心高度 mm")
    parser.add_argument("--frame-width",type=float,default=36.,help="垂直视线画框的物理宽 mm，等比保留全图")
    parser.add_argument("--dpi",type=int,default=150,help="画纸采样分辨率，72–360")
    args=parser.parse_args(argv)
    try:
        w,h=PAGES[args.paper]
        cx,cy=args.center if args.center is not None else (w/2,h*61/210)
        s=Setup(args.radius,args.mirror_height,args.distance,args.eye_height,args.aim,args.frame_width,w,h,cx,cy)
        path=args.input or ROOT/"examples"/(args.example+".png")
        report=make(path,args.out,s,args.dpi)
    except (ValueError,OSError,UnidentifiedImageError,Image.DecompressionBombError) as error:
        parser.exit(2,f"圆镜摹印：{error}\n")
    pct=report["visible_fraction"]
    visible = report["camera_samples"]["visible"]
    total = sum(report["camera_samples"].values())
    print(f"{args.out}/plate.pdf  ·  目标画面可见 {visible}/{total}（{pct:.4%}）  ·  回读见 mirror.png")
    if pct < 1:
        print("阴影线标记缺失画面。请查看 report.json 的原因，再调整纸张、镜高或画框。")


if __name__ == "__main__":
    main()
