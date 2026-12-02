"""Reopen an exported PDF, check scale and ray-trace its actual raster."""
import argparse
from dataclasses import fields
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

from mirror import read_source, sample_proof
from optics import Setup


def check(edition, source, dpi=180):
    try:
        import fitz
    except ImportError as error:
        raise ValueError("请安装 PyMuPDF 以独立栅格化 PDF") from error
    recorded=json.loads((edition/"report.json").read_text(encoding="utf-8"))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=recorded["source_sha256"]:
        raise ValueError("复核图像与生成时原图的 SHA-256 不符")
    setup=Setup(**{f.name:recorded["setup_mm"][f.name] for f in fields(Setup)})
    with fitz.open(edition/"plate.pdf") as document:
        if len(document)!=1:
            raise ValueError("纸样必须恰有一页")
        page=document[0]
        measured=[page.rect.width*25.4/72, page.rect.height*25.4/72]
        if max(abs(a-b) for a,b in zip(measured,(setup.page_width,setup.page_height)))>.02:
            raise ValueError("复核失败，PDF 页面物理尺寸误差超过 0.02 mm")
        pix=page.get_pixmap(matrix=fitz.Matrix(dpi/72,dpi/72),colorspace=fitz.csRGB,alpha=False)
        sheet=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3)
    proof,_,stats=sample_proof(setup,read_source(source),sheet)
    return Image.fromarray(proof),{
        "pdf_size_mm":measured, "raster_dpi":dpi, "raster_pixels":[pix.width,pix.height],
        "pdf_sha256":hashlib.sha256((edition/"plate.pdf").read_bytes()).hexdigest(), **stats}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("edition",type=Path)
    p.add_argument("source",type=Path)
    p.add_argument("--proof",type=Path,help="可选，将 PDF 实际回读另存为新 PNG")
    a=p.parse_args()
    try:
        image,stats=check(a.edition,a.source)
        if a.proof:
            with a.proof.open("xb") as out:
                image.save(out,format="PNG")
        print(json.dumps(stats,indent=2))
    except (OSError,ValueError,KeyError) as err:
        p.exit(2,f"复核：{err}\n")


if __name__=="__main__":
    main()
