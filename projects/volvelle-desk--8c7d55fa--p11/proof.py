"""Measure exported ink, registration marks and cutter outline in page coordinates."""
import csv
import json
import unicodedata
import math
import xml.etree.ElementTree as ET

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
DENSITY = 6   # 152.4 dpi, physical mm are preserved in the PDF


def layer(root, kind):
    item = root.find(f".//*[@id='{kind}']")
    if item is None:
        raise ValueError(f"印稿缺少部件 {kind}")
    return item


def point(node, x, y):
    return np.array([float(node.attrib[x]), float(node.attrib[y])])


def polygon(element):
    points = np.array([list(map(float, v.split(","))) for v in element.get("points").split()])
    # PDF exporters need an explicit closing segment. Geometry routines close the ring themselves.
    if len(points) > 1 and np.array_equal(points[0], points[-1]):
        return points[:-1]
    return points


def as_pdf(data):
    with fitz.open(stream=data, filetype="svg") as svg:
        return svg.convert_to_pdf()


def pix(data, density, gray=False):
    with fitz.open(stream=data, filetype="pdf") as doc:
        p = doc[0].get_pixmap(matrix=fitz.Matrix(density*25.4/72, density*25.4/72), colorspace=fitz.csGRAY if gray else fitz.csRGB, alpha=False)
        return Image.frombytes("L" if gray else "RGB",(p.width,p.height), p.samples)


def ink_points(wheel, group, *, with_core=False):
    mini = ET.Element(wheel.tag, wheel.attrib)
    mini.append(wheel.find(f"{{{NS}}}defs"))
    mini.append(group)
    im = np.asarray(pix(as_pdf(ET.tostring(mini)), DENSITY, gray=True))
    yy,xx = np.where(im < 250)
    if not len(xx):
        raise ValueError(f"印稿 {group.get('id')} 没有可见字形")
    samples = np.column_stack([xx+0.5, yy+0.5]) / DENSITY
    return (samples,samples[im[yy,xx]<200]) if with_core else samples


def turn(points, radians):
    c, s = math.cos(radians), math.sin(radians)
    return points @ np.array([[c,s],[-s,c]])


def angle(point):
    return math.atan2(point[0], -point[1])


def printed_line(line):
    text = line.get("aria-label", "")
    refs = [f"#u{ord(ch):x}" for ch in text if not ch.isspace()]
    uses = list(line)
    if len(refs) != len(uses):
        raise ValueError("字形引用数量与印刷文字不符")
    for glyph, ref in zip(uses, refs):
        if (glyph.tag != f"{{{NS}}}use" or glyph.get("href") != ref
                or glyph.get("{http://www.w3.org/1999/xlink}href") != ref):
            raise ValueError("字形引用与印刷文字不符")
    return text


def printed_text(group, skip=0):
    return "".join(printed_line(line) for line in list(group)[skip:])


def edge_distances(points, poly):
    edges = np.roll(poly, -1, axis=0) - poly
    lengths = np.linalg.norm(edges,axis=1)
    if min(lengths) == 0:
        raise ValueError("窗口含有零长度边")
    diff = points[:,None,:]-poly[None,:,:]
    crosses = edges[:,0]*diff[:,:,1] - edges[:,1]*diff[:,:,0]
    orientation = np.sign(np.sum(poly[:,0]*np.roll(poly[:,1],-1) - poly[:,1]*np.roll(poly[:,0],-1)))
    return orientation * crosses / lengths


def verify(folder, design):
    face, wheel = [ET.parse(folder / f"{name}.svg").getroot() for name in ("face","wheel")]
    holes = [layer(page,"pivot") for page in (face,wheel)]
    hubs = [point(h,"cx","cy") for h in holes]
    for page in (face,wheel):
        if (page.get("width"),page.get("height"),page.get("viewBox")) != ("210mm","297mm","0 0 210 297"):
            raise ValueError("需要 A4 原寸印件")
        scale = layer(page,"scale-50mm")
        if abs(np.linalg.norm(point(scale,"x1","y1")-point(scale,"x2","y2"))-50) > .01:
            raise ValueError("校尺不是 50 mm")
    for h in holes:
        if not math.isclose(2*float(h.get("r")), design["pivot_diameter_mm"], abs_tol=.01):
            raise ValueError("轴孔与设计直径不符")
    boundary = polygon(layer(face,"aperture")) - hubs[0]
    center = boundary.mean(axis=0)
    if len(boundary)<3 or np.min(edge_distances(boundary,boundary)) < -0.00001 or np.min(edge_distances(center[None,:],boundary)) <= 0:
        raise ValueError("验证要求凸多边形窗")
    tip = polygon(layer(face,"pointer"))[0] - hubs[0]
    wheel_edge, face_edge = layer(wheel,"wheel-cut"),layer(face,"face-cut")
    for edge, hub in zip((wheel_edge,face_edge),(hubs[1],hubs[0])):
        if np.linalg.norm(point(edge,"cx","cy") - hub) > .01:
            raise ValueError("轴孔与圆边不同心")
    rr, fr = float(wheel_edge.get("r")), float(face_edge.get("r"))
    if abs(rr-design["wheel_radius_mm"]) > .01 or rr <= fr or np.max(np.linalg.norm(boundary,axis=1)) >= fr:
        raise ValueError("轮盘或窗口尺寸不符")
    # Bound every point of the continuous angular interval by its chord displacement.
    # The raster error is half a pixel diagonal plus a full antialias pixel.
    raster_allowance = (math.sqrt(2)/2 + 1)/DENSITY
    base = design["cut_error_mm"] + design["pivot_play_mm"] + raster_allowance
    tol = math.radians(design["alignment_deg"])
    n = len(design["entries"])
    values, cores, rotations, angles, keys = [], [], [], [], []
    for i,row in enumerate(design["entries"],1):
        mark = layer(wheel,f"mark-{i}")
        bearing = angle(point(mark,"x1","y1")-hubs[1])
        angles.append(bearing)
        rotations.append(angle(tip)-bearing)
        label, value = layer(wheel,f"key-{i}"),layer(wheel,f"value-{i}")
        if (printed_text(label),printed_text(value,skip=1)) != tuple(unicodedata.normalize("NFC",row[field]) for field in ("key","value")):
            raise ValueError(f"第 {i} 档与设计文字不符")
        samples, core = ink_points(wheel,value,with_core=True)
        values.append(samples-hubs[1])
        cores.append(core)
        keys.append(ink_points(wheel,label)-hubs[1])
    # Measure all visible page ink too. A stray mark drawn outside any indexed
    # group would be invisible to a label-only proof. Ignore paper outside the wheel.
    whole = pix(as_pdf((folder/"wheel.svg").read_bytes()),DENSITY,gray=True)
    whole_sheet = np.asarray(whole) < 242
    adjacent_ink = np.asarray(whole.filter(ImageFilter.MinFilter(3))) < 247
    yy,xx = np.where(whole_sheet)
    all_ink = np.column_stack([xx+.5,yy+.5])/DENSITY - hubs[1]
    radial_limit = min(rr, np.max(np.linalg.norm(boundary,axis=1)) + base + 2*rr*math.sin(tol/2) + 2)
    nearby = np.linalg.norm(all_ink,axis=1) <= radial_limit
    all_ink = all_ink[nearby]
    whole_ids = yy[nearby]*whole_sheet.shape[1]+xx[nearby]
    rows = []
    for i,rot in enumerate(rotations):
        own_min, nearest_other, foreign = math.inf, math.inf, []
        for j,ink in enumerate(values):
            rad = np.linalg.norm(ink,axis=1)
            movement = base + 2*rad*math.sin(tol/2)
            dist = edge_distances(turn(ink,rot),boundary)
            if i == j:
                own_min = float(np.min(dist.min(axis=1)-movement))
            else:
                margin = float(np.min(-dist.min(axis=1)-movement))
                nearest_other = min(nearest_other, margin)
                if margin <= 0:
                    foreign.append(j+1)
        key_pts = turn(keys[i],-angles[i])
        key_radii = np.linalg.norm(key_pts,axis=1)
        key_half = np.abs(np.arctan2(key_pts[:,0], -key_pts[:,1]))
        pitch = 2*math.pi/n
        next_gap = (angles[(i+1)%n] - angles[i]) % (2*math.pi)
        # Verify alignment marks, exposed key rim and its own sector.
        key_margin = min(float(key_radii.min()-fr-base),float(rr-key_radii.max()-base),
                         float(np.min(key_radii*np.sin(pitch/2-key_half)-base)))
        covered_xy = ((values[i]+hubs[1])*DENSITY).astype(int)
        core_xy = (cores[i]*DENSITY).astype(int)
        lost = int(np.count_nonzero(~adjacent_ink[core_xy[:,1],core_xy[:,0]]))
        # Rasterizing a group alone and in context can differ at antialiased
        # edges. Compare the entire sheet outside a one-pixel band around it.
        own_ids = np.concatenate([(covered_xy[:,1]+dy)*whole_sheet.shape[1]+covered_xy[:,0]+dx
                                  for dy in (-1,0,1) for dx in (-1,0,1)])
        remaining = all_ink[~np.isin(whole_ids,own_ids)]
        other_margin = math.inf
        if len(remaining):
            remaining_dist = edge_distances(turn(remaining,rot),boundary)
            budget = base + 2*np.linalg.norm(remaining,axis=1)*math.sin(tol/2)
            other_margin = float(np.min(-remaining_dist.min(axis=1)-budget))
        ok = not lost and other_margin>0 and own_min>0 and nearest_other>0 and key_margin>0 and abs(next_gap-pitch)<0.0001
        rows.append(dict(position=i+1,key=design["entries"][i]["key"], value=design["entries"][i]["value"],
            turn_deg=round(math.degrees(rot)%360,4), ink_pixels=len(values[i]), selected_margin_mm=round(own_min,3),
            neighbour_margin_mm=round(nearest_other,3), key_margin_mm=round(key_margin,3), foreign_rows=foreign, missing_pixels=lost, other_ink_margin_mm=round(other_margin,3), passed=bool(ok)))
    return rows


def export_pdf(folder):
    with fitz.open() as pdf:
        for part in ("face","wheel"):
            with fitz.open(stream=as_pdf((folder / f"{part}.svg").read_bytes()),filetype="pdf") as page:
                pdf.insert_pdf(page)
        pdf.save(folder / "print.pdf",garbage=4,deflate=True,no_new_id=True)


def preview(folder, rows):
    # Compose the actual two rendered sheets at the measured stops; no surrogate typesetting.
    density = 4
    page = {}
    for name in ("wheel","face"):
        root = ET.parse(folder / f"{name}.svg").getroot()
        art = pix(as_pdf((folder / f"{name}.svg").read_bytes()),density)
        page[name] = (root,art)
    wheel, wheel_art = page["wheel"]
    face, face_art = page["face"]
    hub = point(layer(face,"pivot"),"cx","cy")*density
    back_hub = point(layer(wheel,"pivot"),"cx","cy")*density
    outer = int(round(float(layer(wheel,"wheel-cut").get("r"))*density)) + 1
    crop = tuple(int(round(i)) for i in (*[hub[0]-outer,hub[1]-outer],*[hub[0]+outer,hub[1]+outer]))
    mask = Image.new("L",face_art.size,0)
    md = ImageDraw.Draw(mask)
    face_radius = float(layer(face,"face-cut").get("r"))*density
    md.ellipse((*list(hub-face_radius),*list(hub+face_radius)), fill=255)
    win = polygon(layer(face,"aperture"))*density
    md.polygon([tuple(v) for v in win],fill=0)
    crop_win = tuple(int(i) for i in (*list(win.min(axis=0)-3),*list(win.max(axis=0)+3)))
    sample = None
    atlas = None
    for i, row in enumerate(rows):
        rotated = wheel_art.rotate(-row["turn_deg"],resample=Image.Resampling.BICUBIC,center=tuple(back_hub),
                                   translate=tuple(hub-back_hub),fillcolor="white")
        view = Image.composite(face_art, rotated, mask)
        tile = view.crop(crop_win)
        if sample is None:
            sample = view.crop(crop)
            atlas = Image.new("RGB",((tile.width+12)*2+12, (tile.height+12)*math.ceil(len(rows)/2)+12),"#dce4dd")
        atlas.paste(tile,(12+(i%2)*(tile.width+12),12+(i//2)*(tile.height+12)))
    sample.save(folder/"assembled.png",optimize=True)
    atlas.save(folder/"all-stops.png",optimize=True)


def save_report(folder, rows):
    (folder/"proof.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (folder/"proof.csv").open("w",encoding="utf-8",newline="") as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
