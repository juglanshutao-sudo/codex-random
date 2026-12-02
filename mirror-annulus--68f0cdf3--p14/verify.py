"""Reopen an exported PDF and check identity, scale, calibration and reflected pixels."""
import argparse
from dataclasses import fields
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from mirror import read_source, sample_proof
from optics import Setup


def measure_marks(page, setup):
    """Read vector paths independently of the writer, in PDF physical units."""
    unit = 25.4/72
    circles, horizontal_lines = [], []
    for path in page.get_drawings():
        if path["type"] not in ("s","fs") or not path.get("stroke_opacity",1):
            continue
        shape = [segment[0] for segment in path["items"]]
        x0,y0,x1,y1 = (v*unit for v in path["rect"])
        if shape == ["c"]*4:
            circles.append([(x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0])
        if shape == ["l"] and abs(y1-y0) < .02:
            horizontal_lines.append([x0,y0,x1])
    expected_ring = [setup.center_x,setup.center_y,2*setup.radius,2*setup.radius]
    expected_ruler = [setup.page_width-31,setup.page_height-7,setup.page_width-11]
    def match(candidates, expected, name):
        if not candidates:
            raise ValueError(f"PDF 缺少可测量的{name}矢量标记")
        closest = min(candidates,key=lambda c:max(abs(a-b) for a,b in zip(c,expected)))
        if max(abs(a-b) for a,b in zip(closest,expected)) > .10:
            raise ValueError(f"PDF {name}尺寸或位置偏差超过 0.10 mm")
        return closest
    cx,cy,diam_x,diam_y = match(circles,expected_ring,"定位圈")
    x0,_,x1 = match(horizontal_lines,expected_ruler,"20 mm 校准尺")
    return {"center_xy_mm":[cx,cy],"diameter_xy_mm":[diam_x,diam_y],"ruler_length_mm":x1-x0}


def visible_marks(sheet, setup):
    """A stored vector path can be hidden by a later white overlay."""
    h,w=sheet.shape[:2]
    def dark(x,y):
        i=np.clip((x*w/setup.page_width).astype(int),0,w-1)
        j=np.clip((y*h/setup.page_height).astype(int),0,h-1)
        return sheet[j,i].mean(axis=-1)<215
    offsets=np.linspace(-.20,.20,7)[:,None]
    t=np.linspace(0,2*np.pi,720,endpoint=False)
    radii=setup.radius+offsets
    ring=dark(setup.center_x+radii*np.cos(t),setup.center_y+radii*np.sin(t))
    line=dark(np.linspace(setup.page_width-31,setup.page_width-11,161),
              setup.page_height-7+offsets)
    arc_ink=float(ring.any(axis=0).mean())
    ruler_ink=float(line.any(axis=0).mean())
    if arc_ink < .20 or ruler_ink < .85:
        raise ValueError(f"PDF 栅格校准标记不清晰：定位圈 {arc_ink:.1%}，校准尺 {ruler_ink:.1%}")
    return {"ring_ink_fraction":arc_ink,"ruler_ink_fraction":ruler_ink}


def check(edition, source, dpi=180, *, max_mae=12., max_tile_mae=45., min_visible=0.):
    try:
        import fitz
    except ImportError as error:
        raise ValueError("请安装 PyMuPDF 以独立栅格化 PDF") from error
    if not (0 <= max_mae <= 255 and 0 <= max_tile_mae <= 255 and 0 <= min_visible <= 1):
        raise ValueError("误差阈值须在 0–255，最低可见比例须在 0–1")
    recorded=json.loads((edition/"report.json").read_text(encoding="utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=recorded["source_sha256"]:
        raise ValueError("复核图像与生成时原图的 SHA-256 不符")
    pdf_bytes = (edition/"plate.pdf").read_bytes()
    pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
    schema = recorded.get("schema")
    if schema not in (1,2):
        raise ValueError("未知纸样报告格式")
    if schema == 2 and recorded.get("pdf_sha256") != pdf_hash:
        raise ValueError("PDF 与生成报告登记的 SHA-256 不符")
    setup=Setup(**{f.name:recorded["setup_mm"][f.name] for f in fields(Setup)})
    with fitz.open(stream=pdf_bytes,filetype="pdf") as document:
        if len(document)!=1:
            raise ValueError("纸样必须恰有一页")
        page=document[0]
        measured=[page.rect.width*25.4/72, page.rect.height*25.4/72]
        if max(abs(a-b) for a,b in zip(measured,(setup.page_width,setup.page_height)))>.02:
            raise ValueError("PDF 页面物理尺寸误差超过 0.02 mm")
        marks = measure_marks(page,setup)
        pix=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),colorspace=fitz.csRGB,alpha=False)
        sheet=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3)
    proof,_,stats=sample_proof(setup,read_source(source),sheet)
    coverage=stats["visible_fraction"]
    if coverage == 0 or coverage < min_visible:
        raise ValueError(f"可见比例 {coverage:.3%}，须有可见像素且达到 {min_visible:.3%}")
    for key,limit,label in [("visible_rgb_mean_absolute_error_0_255",max_mae,"全图"),
                            ("worst_visible_tile_mae_0_255",max_tile_mae,"局部")]:
        if stats[key] > limit:
            raise ValueError(f"PDF 镜中{label}平均色差 {stats[key]:.3f} 超出阈值 {limit:g} / 255")
    marks.update(visible_marks(sheet,setup))
    return Image.fromarray(proof),{
        "verdict":"pass","pdf_size_mm":measured,"calibration_marks":marks,
        "limits":{"max_mae":max_mae,"max_tile_mae":max_tile_mae,"min_visible":min_visible},
        "raster_dpi":dpi,"raster_pixels":[pix.width,pix.height],"pdf_sha256":pdf_hash,
        "pdf_identity":"matched" if schema == 2 else "legacy_unrecorded", **stats}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("edition",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("--proof",type=Path,help="通过后将 PDF 实际回读另存为新 PNG")
    p.add_argument("--max-mae",type=float,default=12.,help="目标可见区域平均绝对色差上限，默认 12/255")
    p.add_argument("--max-tile-mae",type=float,default=45.,help="8×8 分区中最高平均色差上限，默认 45/255")
    p.add_argument("--min-visible",type=float,default=0.,help="目标可见比例下限 0–1；始终要求存在可见像素")
    a=p.parse_args()
    try:
        image,stats=check(a.edition,a.source,max_mae=a.max_mae,max_tile_mae=a.max_tile_mae,min_visible=a.min_visible)
        if a.proof:
            with a.proof.open("xb") as out:
                image.save(out,format="PNG")
        print(json.dumps(stats,indent=2))
    except (OSError,ValueError,KeyError,RuntimeError) as err:
        p.exit(2,f"复核：{err}\n")


if __name__=="__main__":
    main()
