"""Author, export and independently check a paper lookup wheel."""
import argparse
import json
import math
import os
import xml.etree.ElementTree as ET
import sys
import tempfile
import unicodedata
from pathlib import Path

import fitz
import numpy as np

from headings import heading_sheet, verify_headings
from layout import build_pages
from proof import as_pdf, export_pdf, layer, pix, polygon, preview, save_report, verify

BOUNDS = {"wheel_radius_mm": (72,89), "pivot_diameter_mm": (1.5,5),
          "window_fraction": (.45,.98), "alignment_deg": (0,5),
          "cut_error_mm": (0,1.5), "pivot_play_mm": (0,1.5)}


def valid_string(value, field):
    if not isinstance(value,str) or not value.strip() or any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError(f"{field} 必须是可见的单行文字")
    if len(unicodedata.normalize("NFC",value)) > 100:
        raise ValueError(f"{field} 超过 100 字符")


def validate(d):
    if not isinstance(d,dict) or type(d.get("format")) is not int or d["format"]!=1:
        raise ValueError("需要 format 为 1 的设计文件")
    for name in ("title","subtitle"):
        valid_string(d.get(name),name)
    for name,(lo,hi) in BOUNDS.items():
        num = d.get(name)
        if type(num) not in (int,float) or not math.isfinite(num) or not lo<=num<=hi:
            raise ValueError(f"{name} 需在 {lo} 至 {hi} 之间")
    entries = d.get("entries")
    if not isinstance(entries,list) or not 3 <= len(entries) <= 16:
        raise ValueError("需要 3 至 16 个档位")
    names = set()
    for i,row in enumerate(entries,1):
        if not isinstance(row,dict):
            raise ValueError(f"第 {i} 档应包含 key、value")
        for field in ("key","value"):
            valid_string(row.get(field),f"第 {i} 档 {field}")
        key = unicodedata.normalize("NFKC",row["key"]).strip().casefold()
        if key in names:
            raise ValueError(f"重复名称 {row['key']!r}")
        names.add(key)
    if not isinstance(d.get("history",[]),list):
        raise ValueError("历史记录格式错误")


def read_source(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(data)
    return data


def json_text(data):
    return json.dumps(data,indent=2,ensure_ascii=False)+"\n"


def new_file(path, text):
    # Link a complete staged file without replacing another editor's work.
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as file:
        tmp = Path(file.name)
        try:
            file.write(text)
            file.flush()
            os.fsync(file.fileno())
            os.link(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)


def edit(args):
    design = read_source(args.source)
    rows = list(design["entries"])
    history = list(design.get("history",[]))

    def index(raw):
        n = int(raw)
        if not 1 <= n <= len(rows):
            raise ValueError(f"位置需在 1 至 {len(rows)} 之间")
        return n-1

    if args.undo:
        if not history:
            raise ValueError("这份设计没有可撤销的编辑")
        rows = history.pop()
    else:
        history.append(design["entries"])
        if args.set:
            num,key,value = args.set
            rows[index(num)] = dict(key=key,value=value)
        elif args.add:
            rows.append(dict(zip(("key","value"),args.add)))
        elif args.drop:
            rows.pop(index(args.drop))
        else:
            old,new = map(index,args.move)
            rows.insert(new,rows.pop(old))
    design["entries"] = rows
    if history:
        design["history"] = history
    else:
        design.pop("history",None)
    validate(design)
    new_file(args.out,json_text(design))
    print(f"设计已保存 · {len(rows)} 档 · 可撤销 {len(history)} 步 · {args.out}")


def require_pass(rows):
    bad = [str(r["position"]) for r in rows if not r["passed"]]
    if bad:
        raise ValueError(f"档位 {', '.join(bad)} 未通过遮挡或公差校验，请调整版型或文本。")


def check_printed_aperture(page, face_path):
    """Check for cut ink on the actual PDF, independently of SVG raster equivalence."""
    face = ET.parse(face_path).getroot()
    vertices = polygon(layer(face, "aperture"))
    density = 8  # pixels per mm
    scale = density * 25.4 / 72
    bitmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
    rgb = np.frombuffer(bitmap.samples, dtype=np.uint8).reshape(bitmap.height, bitmap.width, 3)
    for number, (start, end) in enumerate(zip(vertices, np.roll(vertices, -1, axis=0)), 1):
        for fraction in (.15, .32, .5, .68, .85):
            x, y = np.rint(density * (start + fraction * (end - start))).astype(int)
            local = rgb[y-2:y+3, x-2:x+3].astype(float)
            red, green = local[:, :, 0], local[:, :, 1]
            if not np.any((red > 1.7 * green) & (red < 210) & (green < 120)):
                raise ValueError(f"PDF 读数窗第 {number} 边缺少印刷剪线")


def inspect_pdf(folder, design):
    with fitz.open(folder / "print.pdf") as pdf:
        if len(pdf)!=2:
            raise ValueError("印刷 PDF 页数应为 2")
        for i,part in enumerate(("face","wheel")):
            page = pdf[i]
            if part == "face":
                check_printed_aperture(page, folder / "face.svg")
                verify_headings(folder,page,design)
            mm = np.array([page.rect.width,page.rect.height])*25.4/72
            if not np.allclose(mm,[210,297],atol=.02):
                raise ValueError("印刷 PDF 不是 A4 原寸")
            with fitz.open() as single:
                single.insert_pdf(pdf,from_page=i,to_page=i)
                printed = np.asarray(pix(single.tobytes(),2))
            svg = np.asarray(pix(as_pdf((folder / f"{part}.svg").read_bytes()),2))
            if printed.shape!=svg.shape or not np.array_equal(printed,svg):
                raise ValueError(f"PDF 第 {i+1} 页与 {part}.svg 实际显像不符")


def build(args):
    design = read_source(args.source)
    out = args.out
    if out.exists():
        raise ValueError(f"输出路径 {out} 已存在，请指定新的目录")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        folder = Path(scratch)/"packet"
        folder.mkdir()
        fontname = build_pages(design,folder)
        rows = verify(folder,design)
        require_pass(rows)
        face = ET.parse(folder/"face.svg").getroot()
        _, hashes, _ = heading_sheet(face,design)
        edition = dict(outline_font=fontname,format=1,positions=len(rows),heading_sha256=hashes)
        (folder/"edition.json").write_text(json_text(edition),encoding="utf-8")
        export_pdf(folder)
        inspect_pdf(folder,design)
        preview(folder,rows)
        save_report(folder,rows)
        (folder/"source.json").write_text(json_text(design),encoding="utf-8")
        folder.rename(out)
    print(f"{out} · {len(rows)} 档全通过 · 2 页 A4 · 字形 {fontname}")


def parser():
    app=argparse.ArgumentParser(description="转盘密窗 · 将有序键值对编译为纸制查询盘。")
    cmds=app.add_subparsers(dest="command",required=True)
    for name,helptext in (("build","编译 A4 印件、装配预览和逐档证明"),("edit","编辑或撤销并另存设计")):
        p=cmds.add_parser(name,help=helptext)
        p.add_argument("source",type=Path)
        p.add_argument("-o","--out",type=Path,required=True)
        if name=="edit":
            action=p.add_mutually_exclusive_group(required=True)
            action.add_argument("--set",nargs=3,metavar=("位置","名称","值"))
            action.add_argument("--add",nargs=2,metavar=("名称","值"))
            action.add_argument("--drop",metavar="位置")
            action.add_argument("--move",nargs=2,metavar=("原位置","新位置"))
            action.add_argument("--undo",action="store_true")
    check=cmds.add_parser("check",help="重开印件，从实际矢量和 PDF 验证")
    check.add_argument("folder",type=Path)
    return app


def main():
    args=parser().parse_args()
    try:
        if args.command=="edit":
            edit(args)
        elif args.command=="build":
            build(args)
        else:
            design=read_source(args.folder/"source.json")
            rows=verify(args.folder,design)
            print(json_text(rows),end="")
            require_pass(rows)
            inspect_pdf(args.folder,design)
            print("通过 · SVG 与两页 PDF 显像一致")
    except (OSError,ValueError,RuntimeError,KeyError,IndexError,ET.ParseError) as exc:
        print(f"转盘密窗 · {exc}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    sys.exit(main())
