#!/usr/bin/env python3
"""Impose reader pages onto two-up saddle signatures with calibrated creep."""
import argparse
import csv
import json
from pathlib import Path
import tempfile

import pymupdf as pdf

from geometry import PT_PER_MM as U, calibrate, faces, number

INK = (.13, .16, .17)
ACCENT = (.75, .24, .12)


def keys(obj, allowed, required, where):
    if not isinstance(obj, dict) or set(obj) - allowed or required - set(obj):
        raise ValueError(f"{where} 字段不完整或有未知字段，必需 {sorted(required)}，可用 {sorted(allowed)}")


def size(values, name):
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError(f"{name} 应为 [宽, 高] 毫米")
    return tuple(number(v, name, .01) for v in values)


def plan(job, doc):
    required = {"source", "sheet_mm", "trim_mm", "inner_safe_mm", "signatures"}
    keys(job, required | {"order"}, required, "工单")
    sw, sh = size(job["sheet_mm"], "sheet_mm")
    w, h = size(job["trim_mm"], "trim_mm")
    safe = number(job["inner_safe_mm"], "inner_safe_mm")
    if sw < 160 or (sw - 2*w) / 2 < 5 or (sh-h) / 2 < 16 or safe >= w:
        raise ValueError("须为至少 160 mm 宽的纸，两侧各留 5 mm，上下各留 16 mm，脊侧安全区须小于页宽")
    order = job.get("order", list(range(1, len(doc) + 1)))
    if not isinstance(order, list) or not order:
        raise ValueError("order 须为非空书页序列")
    for page in order:
        if page is not None and (type(page) is not int or not 1 <= page <= len(doc)):
            raise ValueError(f"源页不存在或页码无效：{page}")
    for index in {p for p in order if p is not None}:
        page = doc[index-1]
        # PyMuPDF reports CropBox y from the top of MediaBox, even when
        # the raw PDF boxes coincide at a nonzero user-space origin.
        media = page.mediabox
        expected_crop = pdf.Rect(media.x0, 0, media.x1, media.height)
        same_boxes = all(abs(a-b) < .0001 for a,b in zip(page.cropbox, expected_crop))
        match_size = all(abs(a-b*U) <= .02 for a,b in zip(page.rect.br, (w,h)))
        if page.rotation or not same_boxes or not match_size:
            raise ValueError(f"源第 {index} 页与 trim_mm 或页面框不匹配。请将每页导出为无旋转、MediaBox=CropBox 的成品尺寸。")
        if page.first_annot or page.first_widget:
            raise ValueError(f"源第 {index} 页含批注或表单，请先将需印刷的外观扁平化。")
    sigs = job["signatures"]
    if not isinstance(sigs, list) or not sigs:
        raise ValueError("至少需要一手")
    capacity = 0
    for sig in sigs:
        keys(sig, {"sheets","basis"}, {"sheets","basis"}, "每手")
        if type(sig["sheets"]) is not int or sig["sheets"] < 1:
            raise ValueError("sheets 必须为正整数")
        capacity += sig["sheets"]*4
    if not 0 <= capacity - len(order) <= 3:
        raise ValueError(f"折手容纳 {capacity} 页，书页共有 {len(order)} 页，仅自动补末尾 0 至 3 页。")
    order = order + [None]*(capacity-len(order))
    start, sequence = 1, []
    for sn, sig in enumerate(sigs, 1):
        count, basis = sig["sheets"], sig["basis"]
        shifts = calibrate(count, basis)
        if shifts[-1].mm > safe + 1e-9:
            raise ValueError(f"第 {sn} 手向脊移动 {shifts[-1].mm:.4f} mm，超过 inner_safe_mm={safe} mm。")
        for depth, (pairs, shift) in enumerate(zip(faces(start,count), shifts)):
            for side, pair in zip(("A","B"), pairs):
                sequence.append((sn, depth+1, count, side, shift, pair,
                                 tuple(order[n-1] for n in pair), basis, shifts[-1].mm))
        start += 4*count
    return sw, sh, w, h, sequence


def line(page, x1, y1, x2, y2, color=INK, width=.45):
    page.draw_line((x1*U,y1*U),(x2*U,y2*U),color=color,width=width)


def label(page, x, y, text, pt=8, color=INK):
    page.insert_text((x*U,y*U),text,fontname="helv",fontsize=pt,color=color)


def press_marks(page, sw, sh, w, h):
    x, y = sw/2-w, (sh-h)/2
    for edge, direction in ((x,-1),(sw-x,1)):
        for cut, vertical in ((y,-1),(sh-y,1)):
            line(page,edge+direction,cut,edge+4*direction,cut)
            line(page,edge,cut+vertical,edge,cut+4*vertical)
    for cut, direction in ((y,-1),(sh-y,1)):
        line(page,sw/2,cut+direction,sw/2,cut+4*direction)


def proof_marks(page, sw, sh, w, row):
    sn, layer, total, side, offset, pair, source, basis, endpoint = row
    shift = offset.mm
    label(page,7,5.5,f"FOLD ALLOWANCE  /  SIGNATURE {sn:02}    SHEET {layer:02}/{total:02}    FACE {side}",9)
    label(page,sw/2+4,5.5,f"ONE EDGE {shift:.3f} mm    SPREAD {2*shift:.3f} mm",8,ACCENT)
    for i, sign in enumerate((1,-1)):
        x = sw/2 + (i-.5)*w
        line(page,x,7.5,x,10.0)
        line(page,x+sign*shift,10,x+sign*shift,12.5,ACCENT,1.1)
        label(page,7+i*sw/2,sh-8.5,
              f"{'L' if i==0 else 'R'}  /  FOLIO {pair[i]}  /  SOURCE {source[i] or 'BLANK'}"
              + (f"     {offset.method.upper()}" if i==0 else ""))
    line(page,7,sh-4,57,sh-4)
    for tick in range(51):
        length = 2 if tick%10==0 else 1 if tick%5==0 else .45
        line(page,7+tick,sh-4,7+tick,sh-4-length)
    label(page,59,sh-3.3,"50 mm",7)
    label(page,sw/2+4,sh-3.3,"UPPER TICK = ZERO    LOWER = APPLIED",7)


def place(page, doc, source, left, top, w, h, delta):
    if source is None or not doc[source-1].get_contents():
        return
    offset = delta * U
    # Intersect the translated artwork with its fixed trim aperture.
    lo, hi = max(0,-offset), min(w*U,w*U-offset)
    source_rect = pdf.Rect(lo,0,hi,h*U)
    target_rect = source_rect + (left*U+offset,top*U,left*U+offset,top*U)
    page.show_pdf_page(target_rect,doc,source-1,clip=source_rect,keep_proportion=False)


def write_calibration(path, rows):
    with path.open("w",newline="",encoding="utf-8") as file:
        out = csv.writer(file)
        out.writerow(("signature","sheet_outer_1","basis","method","observed_edge_mm",
                      "anchor_from_sheet","anchor_to_sheet","applied_edge_mm",
                      "applied_spread_mm","endpoint_linear_mm","vs_endpoint_linear_mm"))
        for sn, layer, total, side, offset, pair, pages, basis, endpoint in rows:
            if side == "A":
                baseline = endpoint*(layer-1)/max(total-1,1)
                out.writerow((sn,layer,next(iter(basis)),offset.method,offset.observed,
                              offset.first_anchor,offset.last_anchor,round(offset.mm,6),
                              round(2*offset.mm,6),round(baseline,6),round(offset.mm-baseline,6)))


def export(jobfile, output):
    job = json.loads(jobfile.read_text(encoding="utf-8"))
    if not isinstance(job,dict) or not isinstance(job.get("source"),str) or not job["source"].strip():
        raise ValueError("source 必须为 PDF 文件路径")
    if output.exists():
        raise ValueError("输出目录已存在，请使用新的输出目录。")
    with pdf.open(jobfile.parent/job["source"]) as source:
        if not source.is_pdf or source.needs_pass:
            raise ValueError("需要可打开的未加密 PDF")
        sw, sh, w, h, rows = plan(job,source)
        output.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
            stage = Path(temporary)/"package"
            stage.mkdir()
            write_calibration(stage/"calibration.csv",rows)
            with pdf.open() as plates, pdf.open() as proofs, (stage/"sheets.csv").open("w",newline="",encoding="utf-8") as f:
                csvout = csv.writer(f)
                csvout.writerow(("pdf_face","signature","sheet_outer_1","face","left_folio","right_folio",
                                 "left_source","right_source","left_dx_mm","right_dx_mm","spread_mm","basis","input"))
                for face_index,row in enumerate(rows,1):
                    sn, layer, total, side, offset, pair, pages, basis, endpoint = row
                    shift = offset.mm
                    mode, raw = next(iter(basis.items()))
                    plate = plates.new_page(width=sw*U,height=sh*U)
                    proof = proofs.new_page(width=sw*U,height=sh*U)
                    proof_marks(proof,sw,sh,w,row)
                    for output_page in (plate, proof):
                        for i, multiplier in enumerate((1,-1)):
                            place(output_page,source,pages[i],sw/2 + (i-1)*w,(sh-h)/2,w,h,multiplier*shift)
                        press_marks(output_page,sw,sh,w,h)
                    csvout.writerow((face_index,sn,layer,side,*pair,*pages,
                                     round(shift,6),round(-shift,6),round(2*shift,6),mode,offset.observed if mode=="edge_profile_mm" else raw))
                for doc, name in ((plates,"press"),(proofs,"proof")):
                    doc.set_metadata({"title":f"Fold Allowance / {name}","creator":"Fold Allowance"})
                    doc.save(stage/f"{name}.pdf",garbage=4,deflate=True)
            stage.rename(output)
    return len(rows)


def main():
    cli = argparse.ArgumentParser(description="书芯进退尺 · 将阅读顺序 PDF 裁齐拼版并输出爬移校样")
    cli.add_argument("job",type=Path,help="UTF-8 JSON 工单")
    cli.add_argument("output",type=Path,help="新建输出目录")
    args=cli.parse_args()
    try:
        count=export(args.job,args.output)
    except (ValueError,OSError,RuntimeError) as exc:
        cli.exit(2,f"工单失败：{exc}\n")
    print(f"{count} 个印面，{count//2} 张纸 → {args.output}/press.pdf, proof.pdf, sheets.csv, calibration.csv")


if __name__ == "__main__":
    main()
