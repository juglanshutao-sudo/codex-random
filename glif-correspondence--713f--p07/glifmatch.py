"""Repair cyclic point and contour order in two closed GLIF 2 outlines."""
import argparse
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np
from scipy.optimize import linear_sum_assignment
from fontTools.designspaceLib import DesignSpaceDocument, DesignSpaceDocumentError
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ufoLib import UFOReader
from fontTools.ufoLib.errors import UFOLibError
from fontTools.ufoLib.glifLib import readGlyphFromString


from proofsheet import blend_ring, review_html, ring_to_pen


def parse(raw):
    root = ET.fromstring(raw)
    if root.tag != "glyph" or root.get("format") != "2":
        raise ValueError("需要 GLIF 2 字形")
    outline = root.find("outline")
    if outline is None or not len(outline):
        raise ValueError("字形没有可匹配的轮廓")
    if any(item.tag != "contour" for item in outline):
        raise ValueError("检测到组件或其他外形元素，请先在字体编辑器分解组件")
    readGlyphFromString(raw, glyphObject=SimpleNamespace(), pointPen=RecordingPointPen(), validate=True)
    arrays, signs, types = [], [], []
    for i, contour in enumerate(outline):
        coords = np.array([(float(p.get("x")), float(p.get("y"))) for p in contour])
        kinds = tuple(p.get("type") for p in contour)
        if "move" in kinds or len(coords) < 2 or not np.isfinite(coords).all():
            raise ValueError(f"轮廓 {i} 开放、点数不足或含非有限坐标")
        area = AreaPen(None)
        ring_to_pen(contour, area)
        if not math.isfinite(area.value) or area.value == 0:
            raise ValueError(f"轮廓 {i} 有向面积为零或溢出，无法确定方向")
        arrays.append(coords)
        signs.append(area.value > 0)
        types.append(kinds)
    points = np.concatenate(arrays)
    lo, hi = points.min(axis=0), points.max(axis=0)
    scale = max(hi-lo)
    norm = [(arr-(hi+lo)/2)/scale for arr in arrays]
    return root, norm, signs, types


def optimum(costs):
    if not len(costs):
        return 0.0
    try:
        rows, columns = linear_sum_assignment(costs)
        return float(costs[rows, columns].sum())
    except ValueError:
        return math.inf


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def analyze(a, b, tolerance=1e-8):
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("容差必须是非负有限数")
    left, aa, asign, atype = parse(a)
    right, bb, bsign, btype = parse(b)
    if left.get("name") != right.get("name"):
        raise ValueError("两份 GLIF 的字形名不同")
    report = dict(format="glif-correspondence/1", glyph=left.get("name"), sha256=[digest(a), digest(b)],
                  tolerance=tolerance, status="incompatible", rows=[])
    if len(aa) != len(bb):
        report["reason"] = f"轮廓数不同：{len(aa)} / {len(bb)}"
        return report
    n = len(aa)
    costs = np.full((n,n), np.inf)
    offsets = {}
    for i, ac in enumerate(aa):
        for j, bc in enumerate(bb):
            if len(ac) != len(bc) or asign[i] != bsign[j]:
                continue
            choices = []
            for shift in range(len(bc)):
                if atype[i] != btype[j][shift:] + btype[j][:shift]:
                    continue
                delta = ac - np.roll(bc, -shift, axis=0)
                choices.append((shift, float(np.sum(delta*delta)/len(ac))))
            if choices:
                costs[i,j] = min(cost for _, cost in choices)
                offsets[i,j] = choices
    best = optimum(costs)
    if not math.isfinite(best):
        report["reason"] = "没有覆盖全部轮廓的一一匹配，请逐项检查点数、线段类型及绕行方向"
        report["compatible_targets"] = [np.flatnonzero(np.isfinite(row)).tolist() for row in costs]
        return report
    report.update(best_cost=best, status="ready")
    for i in range(n):
        row = dict(source=i, point_count=len(aa[i]), choices=[])
        for j in np.flatnonzero(np.isfinite(costs[i])):
            # Fix one edge and solve the remaining assignment. This exposes every
            # admissible global alternative without enumerating permutations.
            rest = optimum(np.delete(np.delete(costs, i, axis=0), j, axis=1))
            for shift, cost in offsets[i,j]:
                if rest+cost <= best+tolerance+1e-14:
                    row["choices"].append(dict(target=int(j), shift=shift, cost=cost, total_if_chosen=rest+cost))
        if len(row["choices"]) != 1:
            report["status"] = "ambiguous"
        report["rows"].append(row)
    return report


def resolve(report, choices):
    if report["status"] == "incompatible":
        raise ValueError(report["reason"])
    selected = {}
    for spec in choices:
        try:
            i, j, shift = map(int, spec.split(":"))
        except ValueError as exc:
            raise ValueError("选择格式应为 源轮廓:目标轮廓:目标起点") from exc
        if i in selected or not 0 <= i < len(report["rows"]):
            raise ValueError(f"源轮廓 {i} 重复或超出范围")
        selected[i] = j, shift
    answer, total = [], 0.0
    for row in report["rows"]:
        i, options = row["source"], row["choices"]
        if i not in selected and len(options) != 1:
            raise ValueError(f"轮廓 {i} 有歧义，使用 --choose 明确选择")
        entry = next((o for o in options if (o["target"],o["shift"]) == selected[i]), None) if i in selected else options[0]
        if entry is None:
            raise ValueError(f"轮廓 {i} 的选择不在补丁候选内")
        answer.append((entry["target"], entry["shift"]))
        total += entry["cost"]
    if len({j for j,_ in answer}) != len(answer) or total > report["best_cost"]+report["tolerance"]+1e-14:
        raise ValueError("组合不符合一一对应或整体容差")
    return answer


def number(x):
    return str(int(x)) if x == int(x) else repr(float(x))


def xml(root):
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def render(a, b, mapping, t):
    if not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("插值位置必须在 0 到 1 之间")
    left, target = ET.fromstring(a), ET.fromstring(b)
    outline = target.find("outline")
    original = list(outline)
    middle = ET.Element("glyph", name=left.get("name"), format="2")
    advance = {}
    for key in ("width","height"):
        aa, bb = left.find("advance"), target.find("advance")
        if any(elem is not None and key in elem.attrib for elem in (aa,bb)):
            x, y = (float(elem.get(key,0)) if elem is not None else 0 for elem in (aa,bb))
            advance[key] = number((1-t)*x+t*y)
    if advance:
        ET.SubElement(middle, "advance", advance)
    target_unicodes = {u.get("hex") for u in target.findall("unicode")}
    for u in left.findall("unicode"):
        if u.get("hex") in target_unicodes:
            middle.append(copy.deepcopy(u))
    mo = ET.SubElement(middle, "outline")
    xy = []
    for i, (j, shift) in enumerate(mapping):
        contour = original[j]
        pts = list(contour)
        contour[:] = pts[shift:]+pts[:shift]
        outline[i] = contour
        ring = blend_ring(left.find("outline")[i],contour,t)
        mo.append(ring)
        xy.extend((float(p.get("x")),float(p.get("y"))) for p in ring)
    flat = np.array(xy)
    x0,y0 = flat.min(axis=0)
    x1,y1 = flat.max(axis=0)
    pad = max(x1-x0,y1-y0,1)*0.06
    view = " ".join(number(v) for v in (x0-pad,-y1-pad,x1-x0+2*pad,y1-y0+2*pad))
    svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox=view)
    ET.SubElement(svg, "title").text = f'{middle.get("name")} · t={t:g}'
    group = ET.SubElement(svg,"g",transform="scale(1 -1)")
    pen = SVGPathPen(None)
    for ring in mo:
        ring_to_pen(ring,pen)
    ET.SubElement(group,"path",d=pen.getCommands(),fill="#183449")
    return xml(target),xml(middle),xml(svg)


def load_pair(args):
    if args.designspace:
        if args.glifs or not args.glyph:
            raise ValueError("--designspace 与 --glyph 配套使用，不能再指定 GLIF 路径")
        doc = DesignSpaceDocument.fromfile(args.designspace)
        sources = doc.sources
        if args.sources:
            sources = []
            for name in args.sources:
                matches = [s for s in doc.sources if s.name == name]
                if len(matches) != 1:
                    raise ValueError(f"来源名称 {name} 不存在或不唯一")
                sources.append(matches[0])
        if len(sources) != 2 or sources[0] is sources[1]:
            raise ValueError("需要两份不同的来源；多母版时用 --sources 选择两个名称")
        pair, upms = [], []
        for src in sources:
            with UFOReader(src.path) as ufo:
                info = SimpleNamespace()
                ufo.readInfo(info)
                upm = getattr(info, "unitsPerEm", None)
                if not isinstance(upm, (int, float)) or not math.isfinite(upm) or upm <= 0:
                    raise ValueError(f"来源 {src.name} 缺少有效的 unitsPerEm")
                upms.append(upm)
                with ufo.getGlyphSet(layerName=src.layerName) as glyphs:
                    pair.append(glyphs.getGLIF(args.glyph))
        if upms[0] != upms[1]:
            raise ValueError(f"两母版 UPM 不同（{upms[0]:g} / {upms[1]:g}），请先统一字体单位")
        return pair
    if len(args.glifs) != 2 or args.glyph or args.sources:
        raise ValueError("请给出两个 GLIF 路径，或给出 designspace 与字形名")
    return [Path(f).read_bytes() for f in args.glifs]


def write_report(path, report):
    with path.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
        f.write("\n")


def verified_report(a,b,patch_path):
    patch = json.loads(patch_path.read_text(encoding="utf-8"))
    if not isinstance(patch, dict):
        raise ValueError("补丁顶层应是 JSON 对象，请重新分析")
    if patch.get("format") != "glif-correspondence/1" or patch.get("sha256") != [digest(a),digest(b)]:
        raise ValueError("补丁格式或母版 SHA-256 不符，请重新分析")
    report = analyze(a,b,patch["tolerance"])
    if patch != report:
        raise ValueError("候选补丁已发生变化，请重新分析；用 --choose 提交选择")
    return report


def apply_patch(a,b,patch_path,out,t,choices):
    report = verified_report(a,b,patch_path)
    mapping = resolve(report,choices)
    fixed,mid,svg = render(a,b,mapping,t)
    if out.exists():
        raise ValueError("输出目录已存在，请选择一个新目录")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp)/"bundle"
        stage.mkdir()
        for name, data in [("aligned.glif",fixed),("instance.glif",mid),("preview.svg",svg)]:
            (stage/name).write_bytes(data)
        with (stage/"review.tsv").open("w",encoding="utf-8",newline="") as f:
            writer = csv.writer(f,delimiter="\t",lineterminator="\n")
            writer.writerow(["source","target","shift","points","choice_count","decision"])
            for row,(j,shift) in zip(report["rows"],mapping):
                writer.writerow([row["source"],j,shift,row["point_count"],len(row["choices"]),
                                 "manual" if any(c.split(":")[0]==str(row["source"]) for c in choices) else "unique"])
        os.rename(stage,out)


def main():
    parser = argparse.ArgumentParser(description="轮廓对位 · 为两份母版生成并复核轮廓对应补丁")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("analyze","review","apply"):
        p = actions.add_parser(name)
        p.add_argument("glifs",nargs="*")
        p.add_argument("--designspace", type=Path)
        p.add_argument("--glyph")
        p.add_argument("--sources",nargs=2,metavar=("SOURCE_A","SOURCE_B"))
        p.add_argument("-o","--out",type=Path,required=True)
        if name == "apply":
            p.add_argument("--patch",type=Path,required=True)
            p.add_argument("--choose",action="append",default=[])
            p.add_argument("--t",type=float,default=0.5)
        elif name == "review":
            p.add_argument("--patch",type=Path,required=True)
        else:
            p.add_argument("--tolerance",type=float,default=1e-8)
    args = parser.parse_args()
    try:
        a,b = load_pair(args)
        if args.action == "analyze":
            report = analyze(a,b,args.tolerance)
            write_report(args.out,report)
            print(report["status"],args.out)
            return 2 if report["status"] == "incompatible" else 0
        if args.action == "review":
            report = verified_report(a,b,args.patch)
            page = review_html(a,b,report)
            with args.out.open("x",encoding="utf-8") as handle:
                handle.write(page)
            print(args.out)
            return 0
        apply_patch(a,b,args.patch,args.out,args.t,args.choose)
        print(args.out/"aligned.glif", args.out/"preview.svg")
    except (ValueError, OSError, ET.ParseError, UFOLibError, DesignSpaceDocumentError, KeyError, TypeError) as exc:
        print(f"轮廓对位：{exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
