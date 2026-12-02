"""Input validation and nominal three-view sightline checks."""
import math
import re
from itertools import accumulate

import numpy as np

from geometry import rail_layout

PAPERS = {"A4": (210, 297), "Letter": (215.9, 279.4)}


class DesignError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise DesignError(message)


def number(value, label, low, high):
    require(type(value) in (float, int) and math.isfinite(value) and low <= value <= high,
            f"{label} must be a finite number in [{low}, {high}]")
    return value


def vector(value, count, label, low=0, high=1000):
    require(isinstance(value, list) and len(value) == count, f"{label} needs {count} coordinates")
    return [number(v, label, low, high) for v in value]


def name(value, label):
    require(isinstance(value, str) and 0 < len(value) <= 48 and value.isascii() and value.isprintable(),
            f"{label} needs 1 to 48 printable ASCII characters for the embedded PDF labels")


def color(value):
    require(isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value), "expected #RRGGBB")


def box(value, label):
    x1, y1, x2, y2 = vector(value, 4, label)
    require(x1 < x2 and y1 < y2, f"{label} must run from upper-left to lower-right")


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def touches(a, b, c, d):
    if any(max(min(a[k], b[k]), min(c[k], d[k])) > min(max(a[k], b[k]), max(c[k], d[k])) for k in (0, 1)):
        return False
    return cross(a,b,c)*cross(a,b,d) <= 0 and cross(c,d,a)*cross(c,d,b) <= 0


def verify_hole(points, w, h, margin, fin, index):
    require(isinstance(points, list) and 3 <= len(points) <= 500, f"P{index} needs a 3..500 vertex aperture")
    for p in points:
        x, y = vector(p, 2, "hole point")
        require(min(x, 1000-x)*w/1000 >= max(margin,fin) and min(y,1000-y)*h/1000 >= margin,
                f"P{index} aperture cuts into the minimum frame or glue fin")
    edges = list(zip(points, points[1:]+points[:1]))
    require(all(a != b for a, b in edges), f"P{index} has a zero-length cut")
    for i, (a,b) in enumerate(edges):
        for j in range(i+2,len(edges)):
            if i == 0 and j == len(edges)-1:
                continue
            require(not touches(a,b,*edges[j]), f"P{index} aperture intersects itself")
    area = sum(a[0]*b[1]-a[1]*b[0] for a,b in edges)
    require(abs(area) > 1, f"P{index} aperture has zero area")
    # Catch adjacent retracing, whose shared endpoint is deliberately skipped above.
    for k, b in enumerate(points):
        a, c = points[k-1], points[(k+1)%len(points)]
        dot = (a[0]-b[0])*(c[0]-b[0]) + (a[1]-b[1])*(c[1]-b[1])
        require(cross(a,b,c) != 0 or dot <= 0, f"P{index} aperture doubles back")


def validate(s, paper):
    require(isinstance(s, dict), "scene must be an object")
    name(s.get("title"), "title")
    name(s.get("subtitle"), "subtitle")
    w, h = vector(s.get("panel_mm"), 2, "panel_mm", 25, 400)
    for key, lo, hi in [("flare_mm",1,25),("fin_mm",2,15),("frame_min_mm",1,30),
                        ("eye_distance_mm",40,3000),("eye_travel_mm",0,100)]:
        number(s.get(key), key, lo, hi)
    layers = s.get("layers")
    require(isinstance(layers,list) and 2 <= len(layers) <= 12,"choose 2..12 layers")
    gaps = vector(s.get("gaps_mm"),len(layers)-1,"gaps_mm",2,90)
    fins, webs, folds, flat = rail_layout(gaps,s["flare_mm"],s["fin_mm"])
    pw, ph = PAPERS[paper]
    require(w <= pw-32 and h <= ph-137 and flat <= pw-32,
            f"Parts exceed the printable {paper} envelope ({pw-32:.1f} x {ph-137:.1f} mm). "
            f"Card {w:g} x {h:g}, rail {flat:.1f} x {h:g}. Reduce size or gaps.")
    for index, layer in enumerate(layers, 1):
        require(isinstance(layer,dict), "layer must be an object")
        name(layer.get("name"), "layer name")
        color(layer.get("ink"))
        if index == len(layers):
            require(layer.get("hole") == [], "last layer must be a solid backdrop")
        else:
            verify_hole(layer.get("hole"),w,h,s["frame_min_mm"],s["fin_mm"],index)
        for key in ("art","targets"):
            require(isinstance(layer.get(key),list),f"P{index} {key} must be a list")
        for mark in layer["art"]:
            require(isinstance(mark,dict),"art mark must be an object")
            color(mark.get("color"))
            kind = mark.get("type")
            if kind in ("line","polygon"):
                p = mark.get("points")
                require(isinstance(p,list) and len(p) >= (2 if kind=="line" else 3),
                        f"{kind} has too few points")
                for point in p:
                    vector(point,2,"art point")
                if kind == "line":
                    number(mark.get("weight"),"line weight",0.1,100)
            elif kind == "ellipse":
                box(mark.get("box"),"ellipse")
            elif kind == "label":
                name(mark.get("text"),"art label")
                vector(mark.get("at"),2,"label position")
                number(mark.get("size"),"label size",2,200)
            else:
                raise DesignError(f"unknown art mark {kind!r}")
        for target in layer["targets"]:
            require(isinstance(target,dict),"target must be an object")
            name(target.get("name"),"target name")
            box(target.get("box"),"target")
    return fins, webs, folds, flat


def inside(x, y, ring):
    result = np.zeros(np.broadcast_shapes(x.shape,y.shape),dtype=bool)
    for (x0,y0),(x1,y1) in zip(ring,ring[1:]+ring[:1]):
        if y0 != y1:
            result ^= ((y0 > y) != (y1 > y)) & (x < (x1-x0)*(y-y0)/(y1-y0)+x0)
    return result


def centres(a,b,n):
    return a+(np.arange(n)+0.5)*(b-a)/n


def preflight(s, paper):
    fins, webs, folds, length = validate(s,paper)
    w,h = s["panel_mm"]
    depth = list(accumulate(s["gaps_mm"],initial=0))
    distance = s["eye_distance_mm"]
    layers = s["layers"]
    notes = []
    eyes = []
    for label, dx in [("left",-s["eye_travel_mm"]),("centre",0),("right",s["eye_travel_mm"])]:
        eye_x, eye_y = 500 + dx*1000/w, 500
        fx,fy = np.meshgrid(centres(0,1000,256),centres(0,1000,180))
        remaining = inside(fx,fy,layers[0]["hole"])
        aperture_count = int(np.count_nonzero(remaining))
        require(aperture_count > 0, "front aperture is smaller than the sightline sampling grid")
        for layer,z in zip(layers[1:],depth[1:]):
            k = (distance+z)/distance
            x = eye_x+(fx-eye_x)*k
            y = eye_y+(fy-eye_y)*k
            on_card = (x>=0)&(x<=1000)&(y>=0)&(y<=1000)
            remaining &= ~on_card | inside(x,y,layer["hole"])
        leaked = int(np.count_nonzero(remaining))
        leak = 100 * leaked / aperture_count
        if leaked:
            notes.append(f"{label}: {leaked}/{aperture_count} aperture rays miss all cards ({leak:.6g}%)")
        targets = []
        for i,layer in enumerate(layers):
            for target in layer["targets"]:
                x1,y1,x2,y2 = target["box"]
                x,y = np.meshgrid(centres(x1,x2,31),centres(y1,y2,31))
                on_paper = ~inside(x,y,layer["hole"])
                count = int(np.count_nonzero(on_paper))
                require(count > 0,f"P{i+1} target {target['name']!r} lies in its cutout")
                visible = on_paper.copy()
                for earlier,z in zip(layers[:i],depth[:i]):
                    k = (distance+z)/(distance+depth[i])
                    u = eye_x+(x-eye_x)*k
                    v = eye_y+(y-eye_y)*k
                    outside = (u<0)|(u>1000)|(v<0)|(v>1000)
                    # Outside the front card is outside the intended viewing window.
                    visible &= inside(u,v,earlier["hole"]) | (outside if z else False)
                seen = int(np.count_nonzero(visible))
                percent = 100 * seen / count
                targets.append(dict(card=i+1,name=target["name"],visible_samples=seen,
                                    paper_samples=count,visible_pct=percent))
                if 4*seen < 3*count:
                    notes.append(f"{label}: P{i+1} {target['name']} {seen}/{count} samples visible ({percent:.6g}%)")
        eyes.append(dict(view=label,eye_offset_mm=dx,aperture_rays=aperture_count,
                         leaked_rays=leaked,light_leak_pct=leak,targets=targets))
    frames=[]
    for i,layer in enumerate(layers[:-1]):
        xs,ys=zip(*layer["hole"])
        values=[min(xs)*w/1000,(1000-max(xs))*w/1000,min(ys)*h/1000,(1000-max(ys))*h/1000]
        frames.append(dict(card=i+1, **{key:round(value,4) for key,value in zip(
            ("left_mm","right_mm","top_mm","bottom_mm"),values)}))
    return dict(title=s["title"],paper=paper,panel_mm=s["panel_mm"],stations_mm=depth,
                open_width_mm=w+2*s["flare_mm"],flare_mm=s["flare_mm"],fin_mm=s["fin_mm"],
                eye_distance_mm=distance,frames=frames,
                rail_flat_mm=round(length,5),fin_starts_mm=[round(a,5) for a,b in fins],
                scores=[dict(at_mm=round(p,5),kind=t) for p,t in folds],
                views=eyes, warnings=notes)
