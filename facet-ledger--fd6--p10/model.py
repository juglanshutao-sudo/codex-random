"""Validation and ledger creation. Design distances and output coordinates are mm."""
from collections import Counter
from math import cos, isfinite, radians, sin, tau

from geometry import EPS, area, audit, blank, clip, dot, vertices, volume


def keys(obj, allowed, required, where):
    if not isinstance(obj, dict):
        raise ValueError(f"{where} must be an object")
    if set(obj) - set(allowed) or set(required) - set(obj):
        raise ValueError(f"{where} fields: required {', '.join(required)}, allowed {', '.join(allowed)}")


def number(x, low, high, where):
    if type(x) not in (int, float) or not low <= x <= high or not isfinite(x):
        raise ValueError(f"{where} must be a finite number from {low:g} through {high:g}")
    return x


def name(x, where):
    if not isinstance(x, str) or not 1 <= len(x.strip()) <= 56 or not x.isprintable():
        raise ValueError(f"{where} must contain 1–56 printable characters")
    return x.strip()


def header(design):
    fields = ["title", "blank_mm", "gear", "tiers"]
    keys(design, fields, fields, "design")
    title = name(design["title"], "title")
    sizes = design["blank_mm"]
    if not isinstance(sizes, list) or len(sizes) != 3:
        raise ValueError("blank_mm must contain three positive spans [x,y,z]")
    for x in sizes:
        number(x, 0.001, 100000, "blank span in mm")
    if min(sizes) / max(sizes) < 1e-6:
        raise ValueError("blank aspect ratio below supported resolution")
    gear = design["gear"]
    if type(gear) is not int or not 2 <= gear <= 720:
        raise ValueError("gear must be an integer from 2 through 720")
    if not isinstance(design["tiers"], list) or len(design["tiers"]) > 128:
        raise ValueError("tiers must be an array of at most 128 objects")
    return title, sizes, gear


def iter_cuts(design, sizes, gear):
    seq = 0
    for tier_id, tier in enumerate(design["tiers"], 1):
        required = ["name", "side", "angle_deg", "indices"]
        keys(tier, required + ["offset_mm", "depth_mm", "through_faces"], required, f"tier {tier_id}")
        tier_name = name(tier["name"], "tier name")
        side = tier["side"]
        if side not in ("crown", "pavilion"):
            raise ValueError("side must be crown or pavilion")
        sign = 1 if side == "crown" else -1
        angle = number(tier["angle_deg"], 0, 90, "angle_deg")
        indices = tier["indices"]
        if not isinstance(indices, list) or not 1 <= len(indices) <= gear:
            raise ValueError("indices must contain 1 through gear entries")
        settings = [field for field in ("offset_mm","depth_mm","through_faces") if field in tier]
        if len(settings) != 1:
            raise ValueError("supply exactly one of offset_mm, depth_mm and through_faces")
        field = settings[0]
        if field == "through_faces":
            setting = tier[field]
            if (not isinstance(setting,list) or len(setting)!=3 or
                    not all(isinstance(tag,str) for tag in setting) or len(set(setting))!=3):
                raise ValueError("through_faces requires three distinct face IDs")
        else:
            setting = number(tier[field], 0 if field == "depth_mm" else -1e7, 1e7, field)
        for index in indices:
            if type(index) is not int or not 0 <= index < gear:
                raise ValueError(f"index must be an integer from 0 through {gear-1}")
            seq += 1
            if seq > 360:
                raise ValueError("a proof supports at most 360 cuts")
            az, tilt = tau*index/gear, radians(angle)
            n = (sign*sin(az)*sin(tilt), cos(az)*sin(tilt), sign*cos(tilt))
            n = tuple(0. if abs(v) < 1e-15 else v for v in n)
            support = sum(abs(v)*s/2 for v, s in zip(n, sizes))
            op = dict(step=seq, label=f"F{seq:03}", tier=tier_id, tier_name=tier_name,
                      side=side, angle_deg=angle, index=index, setting=field)
            if field == "through_faces":
                op.update(target_faces=setting, normal=n)
            else:
                op.update(value_mm=setting, normal=n,
                          offset_mm=setting if field == "offset_mm" else support-setting)
            yield op


def resolve_meet(mesh, op, scale):
    """Find a single currently exposed mesh vertex shared by all three faces."""
    tags = op["target_faces"]
    missing = [tag for tag in tags if tag not in mesh]
    if missing:
        raise ValueError(f'step {op["step"]}: inactive or unknown face(s): {", ".join(missing)}')
    common = set(mesh[tags[0]]).intersection(mesh[tags[1]],mesh[tags[2]])
    if len(common) != 1:
        raise ValueError(f'step {op["step"]}: {tags} identify {len(common)} live meets; expected one')
    target = next(iter(common))
    op["target_xyz_mm"] = [v*scale for v in target]
    op["offset_mm"] = dot(op["normal"],target)*scale



def snapshot(mesh, scale):
    pts = vertices(mesh)
    support = {p: [] for p in pts}
    for tag, face in mesh.items():
        for p in face:
            support[p].append(tag)
    return [dict(xyz_mm=[x*scale for x in p], faces=sorted(support[p])) for p in pts]


def build(design):
    title, sizes, gear = header(design)
    scale = max(sizes)
    mesh, planes = blank([s/scale for s in sizes])
    start = volume(mesh)
    prev = start
    steps = []
    for op in iter_cuts(design, sizes, gear):
        if op["setting"] == "through_faces":
            resolve_meet(mesh, op, scale)
        tag = op["label"]
        n, d = op["normal"], op["offset_mm"]/scale
        old = set(mesh)
        mesh, event = clip(mesh, planes, tag, n, d)
        planes[tag] = n, d
        check = audit(mesh, planes, prev)
        steps.append(dict(**op, event=event, erased=sorted(old-set(mesh)),
                          removed_mm3=(prev-check["volume"])*scale**3,
                          volume_mm3=check["volume"]*scale**3,
                          cap_area_mm2=area(mesh[tag])*scale**2 if tag in mesh else 0.,
                          vertices=check["vertices"], edges=check["edges"], faces=check["faces"],
                          euler=check["euler"], max_violation_mm=check["max_violation"]*scale,
                          meetpoints=snapshot(mesh, scale)))
        prev = check["volume"]
    polygons = {tag:dict(normal=planes[tag][0], offset_mm=planes[tag][1]*scale,
                         area_mm2=area(face)*scale**2,
                         xyz_mm=[[x*scale for x in p] for p in face]) for tag, face in mesh.items()}
    pts = vertices(mesh)
    spans = [(max(row)-min(row))*scale for row in zip(*pts)] if pts else [0.,0.,0.]
    return dict(format="facet-ledger/2", title=title, blank_mm=sizes, gear=gear,
                tolerance_mm=EPS*scale, steps=steps, facets=polygons, spans_mm=spans,
                initial_volume_mm3=start*scale**3, final_volume_mm3=prev*scale**3,
                events=dict(Counter(s["event"] for s in steps)))
