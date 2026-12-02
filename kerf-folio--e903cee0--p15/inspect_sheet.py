"""Read the exported paths back and check millimetre scale, tool layers and mating dimensions."""
import json
from cutbands import material_clearance
from xml.etree import ElementTree as ET
from drawing import S, coupon, pair
from record import checked_beam, finite, lot_id, q, require, slot_series


def shape(node):
    return (node.tag, sorted(node.attrib.items()), (node.text or "").strip(), [shape(c) for c in node])


def points(polygon):
    pts = [tuple(map(float, p.split(","))) for p in polygon.attrib["points"].split()]
    require(all(len(pt)==2 for pt in pts), "bad polygon point")
    for a,b in zip(pts, pts[1:]+pts[:1]):
        require(all(map(lambda x: finite(x)==x, a)), "non-finite point")
        require((a[0] == b[0]) != (a[1] == b[1]), "cut edge must be nonzero and orthogonal")
    return pts


def inspect(r, root):
    require(root.tag == S+"svg", "expected SVG")
    dims = []
    for key in ("width","height"):
        value = root.attrib[key]
        require(value.endswith("mm"), "expected mm physical size")
        dims.append(finite(float(value[:-2])))
    require(list(map(float,root.attrib["viewBox"].split())) == [0,0,*dims], "viewBox must be 1:1 mm")
    info = json.loads(root.findtext(S+"metadata") or "{}")
    require(info["lot"] == lot_id(r), "sheet belongs to another coupon series")
    kind = info["kind"]
    require(kind in ("coupon","pair"), "unknown sheet type")
    layout = info.get("layout", 1)
    require(layout in (1,2), "unknown sheet layout version")
    expected = coupon(r,layout) if kind == "coupon" else pair(r, finite(info["nominal_tab_mm"]),layout)
    require(shape(root) == shape(expected), "sheet geometry, engraving or tool layers differ from record")
    cut = root.find(f"{S}g[@id='cut']")
    contours = [points(p) for p in cut]
    require(all(0<x<dims[0] and 0<y<dims[1] for c in contours for x,y in c), "cut lies outside page")
    result = {"kind":kind, "lot":info["lot"], "page_mm":dims, "closed_contours":len(contours)}
    comb = contours[0]
    gaps = [(comb[i][0],comb[i+3][0]) for i in range(1,len(comb)-3,4)]
    widths = [q(right-left) for left,right in gaps]
    webs = [q(right[0]-left[1]) for left,right in zip(gaps,gaps[1:])]
    webs += [q(gaps[0][0]-comb[0][0]),q(comb[-2][0]-gaps[-1][1])]
    k = r["selection"]["full_kerf_mm"] if r["selection"] is not None else r["kerf_mm"]
    widest_beam = checked_beam(r)
    require(min(webs)>widest_beam, "beam consumes the web between slots or side margins")
    result.update(slot_paths_mm=widths, full_kerf_mm=k, minimum_web_mm=min(webs),
                  checked_beam_width_mm=widest_beam, remaining_web_mm=q(min(webs)-widest_beam))
    result.update(material_clearance(contours,root.find(f"{S}g[@id='engrave']"),dims,widest_beam))
    if kind == "coupon":
        require(widths == slot_series(r), "slot series mismatch")
    else:
        tongue = contours[1]
        tab_width = q(tongue[3][0]-tongue[2][0])
        k = r["selection"]["full_kerf_mm"]
        require(tab_width>widest_beam, "widest observed beam consumes the finished tab")
        finished_gap = q(widths[0] + k - (tab_width-k))
        require(abs(finished_gap-r["selection"]["finished_clearance_mm"]) < .000003,
                "exported clearance differs from selected fit")
        result.update(tab_path_mm=tab_width, finished_clearance_mm=finished_gap)
    chosen = r["selection"]
    if chosen and "kerf_range_mm" in chosen:
        lo,hi = chosen["kerf_range_mm"]
        spread = {"full_kerf_mm":[lo,hi], "stock_fit_clearance_mm":[
            q(chosen["stock_slot_path_mm"]+beam-r["stock_mm"]) for beam in (lo,hi)]}
        if kind == "pair":
            clearances = [q(widths[0]-tab_width+2*beam) for beam in (lo,hi)]
            spread.update(finished_tab_mm=[q(tab_width-hi),q(tab_width-lo)],
                          finished_slot_mm=[q(widths[0]+lo),q(widths[0]+hi)],
                          pair_clearance_mm=clearances,
                          pair_crosses_zero=clearances[0]<0<clearances[1])
        result["observed_variation"] = spread
    return result
