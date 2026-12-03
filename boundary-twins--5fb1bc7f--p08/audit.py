"""Audit gbXML adjacency independently of referenced surface IDs."""
from collections import Counter
from dataclasses import dataclass, field
import math
import xml.etree.ElementTree as ET

from geometry import Face, dot, sub
from exchange import ExchangeFace, find_reuse

SCALES = dict(Meters=1, Millimeters=.001, Centimeters=.01, Kilometers=1000,
              Feet=.3048, Inches=.0254, Yards=.9144, Miles=1609.344)
INTERNAL = {"InteriorWall", "InteriorFloor", "Ceiling"}
OUTDOOR = {"ExteriorWall", "Roof", "ExposedFloor", "SlabOnGrade", "UndergroundWall",
           "UndergroundSlab", "UndergroundCeiling"}


class SafeTree(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("输入包含 DTD；请导出独立的 gbXML 文件")


def load_xml(data):
    root = ET.fromstring(data, parser=ET.XMLParser(target=SafeTree()))
    tag = root.tag
    if tag not in ("gbXML", "{http://www.gbxml.org/schema}gbXML", "{https://www.gbxml.org/schema}gbXML"):
        raise ValueError("根元素应为 gbXML")
    prefix = tag[:-5]
    if prefix:
        for item in root.iter():
            if item.tag.startswith(prefix):
                item.tag = item.tag[len(prefix):]
    return root


def unit_scale(name):
    if name not in SCALES:
        raise ValueError(f"未知长度单位 {name!r}")
    return SCALES[name]


def read_face(loop, scale, options, overlay):
    if loop is None:
        raise ValueError("缺少 PlanarGeometry/PolyLoop")
    points = []
    for point in loop.findall("CartesianPoint"):
        xyz = [float(n.text or "") * scale for n in point.findall("Coordinate")]
        if len(xyz) != 3 or not all(math.isfinite(x) for x in xyz):
            raise ValueError("CartesianPoint 需要三个有限坐标")
        points.append(tuple(xyz))
    face = Face.make(points, options.plane_m)
    with overlay.scope():
        geom = overlay.polygon(face.project(points))
        if overlay.area(geom) <= options.area_m2:
            raise ValueError("面面积未超过面积容差")
    return face


def read_planar(planar, default_unit, opts, overlay):
    if planar is None:
        raise ValueError("缺少 PlanarGeometry")
    loops = planar.findall("PolyLoop")
    if len(loops) != 1:
        raise ValueError("PlanarGeometry 需要恰好一个简单环")
    return read_face(loops[0], unit_scale(planar.get("unit", default_unit)), opts, overlay)


@dataclass
class Fragment:
    face: Face
    label: str
    ref: str | None = None
    matched: set = field(default_factory=set)


@dataclass
class Room:
    name: str
    boundary: list = field(default_factory=list)
    shell: list = field(default_factory=list)
    refs: list = field(default_factory=list)
    bad_boundary: bool = False
    bad_shell: bool = False
    complete: bool = False


def closed(fragments):
    # Split collinear edges at existing vertices so a tiled face and its
    # unsplit neighbour can still certify a closed boundary set.
    rings = [[tuple(round(x, 9) for x in p) for p in fragment.face.points] for fragment in fragments]
    if len(rings) < 4:
        return False
    vertices = set(p for ring in rings for p in ring)
    edges = Counter()
    for pts in rings:
        for a, b in zip(pts, pts[1:] + pts[:1]):
            ab = sub(b, a)
            length2 = dot(ab, ab)
            if length2 == 0:
                return False
            split = [(0, a), (1, b)]
            for p in vertices:
                ap = sub(p, a)
                t = dot(ap, ab) / length2
                if 0 < t < 1 and math.dist(ap, tuple(t*x for x in ab)) < 1e-8:
                    split.append((t, p))
            ordered = sorted(split)
            for (_, u), (_, v) in zip(ordered, ordered[1:]):
                edges[tuple(sorted((u,v)))] += 1
    return bool(edges) and all(n == 2 for n in edges.values())


def require_ids(items, name):
    seen = set()
    for item in items:
        key = item.get("id")
        if not key or key in seen:
            raise ValueError(f"{name} 缺少 ID 或 ID 重复：{key!r}")
        seen.add(key)


def room_data(node, root_unit, shell_unit, opts, overlay, diagnostics):
    room = Room(node.attrib["id"])
    for idx, boundary in enumerate(node.findall("SpaceBoundary"), 1):
        ref = boundary.get("surfaceIdRef")
        if ref:
            room.refs.append(ref)
        planar = boundary.find("PlanarGeometry")
        if planar is None:
            continue  # A reference alone supplies no geometric evidence.
        label = f"SpaceBoundary[{idx}]"
        try:
            face = read_planar(planar, root_unit, opts, overlay)
            room.boundary.append(Fragment(face, label, ref))
        except ValueError as exc:
            diagnostics.append([room.name, label, str(exc)])
            room.bad_boundary = True
    for idx, shell in enumerate(node.findall("ShellGeometry"), 1):
        sc_name = shell.get("unit", shell_unit)
        for no, loop in enumerate(shell.findall("ClosedShell/PolyLoop"), 1):
            label = f"ShellGeometry[{idx}]/PolyLoop[{no}]"
            try:
                face = read_face(loop, unit_scale(sc_name), opts, overlay)
                room.shell.append(Fragment(face, label))
            except ValueError as exc:
                diagnostics.append([room.name, label, str(exc)])
                room.bad_shell = True
    # Prefer analytical geometry; do not let a complete inner shell certify a
    # partly supplied analytical boundary set as complete.
    if room.boundary or room.bad_boundary:
        room.complete = not room.bad_boundary and closed(room.boundary)
    else:
        room.complete = not room.bad_shell and closed(room.shell)
    return room


def coverage(surface, target, fragments, surface_id, opts, overlay):
    union = None
    hits = []
    for fragment in fragments:
        other = fragment.face
        if not surface.coplanar(other, opts.plane_m, opts.angle_deg):
            continue
        geom = overlay.polygon(surface.project(other.points))
        clip = overlay.intersect(target, geom)
        area = overlay.area(clip)
        if area <= opts.area_m2:
            continue
        fragment.matched.add(surface_id)
        hits.append({"face": fragment.label, "intersection_m2": area, "surface_ref": fragment.ref,
                     "winding": "parallel" if dot(surface.normal, other.normal) >= 0 else "opposed"})
        union = overlay.union(union, clip)
    return union, hits


def interior_side(surface, room, tolerance):
    # A supporting plane can certify which half-space contains the room even
    # if the exporter reversed a face. Reentrant rooms may straddle the plane.
    for group in (room.shell, room.boundary):
        distances = [dot(sub(p, surface.origin), surface.normal)
                     for fragment in group for p in fragment.face.points]
        if not distances:
            continue
        above, below = max(distances) > tolerance, min(distances) < -tolerance
        if above != below:
            return "+" if above else "-"
    return "?"


def analyze_surface(node, rooms, opts, root_unit, overlay, exchange_candidates):
    sid = node.attrib["id"]
    kind = node.get("surfaceType", "")
    declared = [x.get("spaceIdRef", "") for x in node.findall("AdjacentSpaceId")]
    declared_set = set(declared)
    record = dict(surface=sid, surface_type=kind, declared=declared, area_m2=None,
                  geometry_rooms=[], rooms={}, flags=[], common_m2=None, common_residual_m2=None)
    flags = record["flags"]
    if len(declared) != len(declared_set):
        flags.append("duplicate_declaration")
    if declared_set - rooms.keys():
        flags.append("unknown_space_id")
    try:
        planar = node.find("PlanarGeometry")
        surface = read_planar(planar, root_unit, opts, overlay)
        target = overlay.polygon(surface.project(surface.points))
        area = record["area_m2"] = overlay.area(target)
    except ValueError as exc:
        record.update(status="invalid_surface", error=str(exc))
        return record
    coverage_geoms = {}
    for name, room in rooms.items():
        boundary, b_hits = coverage(surface, target, room.boundary, sid, opts, overlay)
        shell, s_hits = coverage(surface, target, room.shell, sid, opts, overlay)
        use_boundary = bool(room.boundary or room.bad_boundary)
        chosen, hits = (boundary, b_hits) if use_boundary else (shell, s_hits)
        if chosen is None and name not in declared_set and shell is None:
            continue
        overlap = overlay.area(chosen) if chosen is not None else 0
        extent = dict(source="SpaceBoundary" if use_boundary else "ClosedShell",
                      covered_m2=overlap, residual_m2=max(0, area-overlap), side=interior_side(surface, room, opts.plane_m),
                      thermal_m2=overlay.area(boundary) if boundary is not None else 0,
                      shell_m2=overlay.area(shell) if shell is not None else 0,
                      complete_room=room.complete, matching_faces=hits)
        if chosen is not None:
            coverage_geoms[name] = chosen
        record["rooms"][name] = extent
    actual = set(coverage_geoms)
    record["geometry_rooms"] = sorted(actual)
    only_geometry = record["geometry_only"] = sorted(actual-declared_set)
    only_declared = record["declared_only"] = sorted(declared_set-actual)
    if only_geometry:
        flags.append("undeclared_geometry")
    if only_declared:
        flags.append("declaration_without_overlap")
    residuals = [record["rooms"][key]["residual_m2"] for key in actual]
    if len(actual) == 2:
        a, b = sorted(actual)
        shared = overlay.area(overlay.intersect(coverage_geoms[a], coverage_geoms[b]))
        record.update(common_m2=shared, common_residual_m2=max(0, area-shared))
        residuals.append(record["common_residual_m2"])
        sides = [record["rooms"][k]["side"] for k in (a,b)]
        if "?" in sides:
            flags.append("side_unverified")
        elif sides[0] == sides[1]:
            flags.append("same_side")
    if any(remainder > opts.area_m2 for remainder in residuals):
        flags.append("partial_coverage")
    if len(actual) > 2:
        flags.append("multiple_rooms")
    if any(not room.complete for room in rooms.values()) or not rooms:
        flags.append("incomplete_room_evidence")
    if len(actual) == 1 and kind in INTERNAL or len(actual) == 2 and kind in OUTDOOR:
        flags.append("surface_type_conflict")
    if kind == "Shade" and not declared and not actual:
        status = "shade"
    elif "same_side" in flags or "multiple_rooms" in flags:
        status = "ambiguous"
    elif "duplicate_declaration" in flags or "unknown_space_id" in flags:
        status = "invalid_declaration"
    elif "incomplete_room_evidence" in flags or "side_unverified" in flags:
        status = "unverified"
    elif only_declared and only_geometry:
        status = "wrong_neighbor"
    elif only_geometry:
        status = "missing_neighbor"
    elif only_declared:
        status = "unsupported_neighbor"
    elif "partial_coverage" in flags:
        status = "partial"
    elif "surface_type_conflict" in flags:
        status = "type_conflict"
    elif not actual:
        status = "unverified"
    else:
        status = "matched_interior" if len(actual)==2 else "matched_single"
    if (len(actual) == 2 and kind != "Shade" and record["common_m2"] > opts.area_m2
            and not {"side_unverified", "same_side", "incomplete_room_evidence"}.intersection(flags)):
        fragments = []
        for name in record["geometry_rooms"]:
            room = rooms[name]
            chosen = room.boundary if record["rooms"][name]["source"] == "SpaceBoundary" else room.shell
            fragments.append([part.face for part in chosen if sid in part.matched])
        exchange_candidates.append(ExchangeFace(surface, record, fragments))
    record["status"] = status
    return record


def audit(data, opts, overlay):
    root = load_xml(data)
    root_unit = root.get("lengthUnit")
    unit_scale(root_unit)
    version = root.get("version", "")
    shell_unit = root_unit
    if opts.shell_default == "Meters" or (opts.shell_default == "auto" and version == "6.01"):
        shell_unit = "Meters"
    diagnostics = []
    nodes = root.findall("Campus/Building/Space")
    surfaces = root.findall("Campus/Surface")
    require_ids(nodes, "Space")
    require_ids(surfaces, "Surface")
    if not surfaces:
        raise ValueError("Campus 下没有 Surface")
    rooms = {n.attrib["id"]: room_data(n, root_unit, shell_unit, opts, overlay, diagnostics) for n in nodes}
    records = []
    exchange_candidates = []
    for node in surfaces:
        with overlay.scope():
            records.append(analyze_surface(node, rooms, opts, root_unit, overlay, exchange_candidates))
    overlaps, exchange_area = find_reuse(exchange_candidates, opts, overlay)
    ids = {r["surface"] for r in records}
    for room in rooms.values():
        if not room.complete:
            diagnostics.append([room.name, "incomplete_room", "房间的分析边界集缺失、开放或未能逐边配对"])
        for ref in sorted(set(room.refs)-ids):
            diagnostics.append([room.name, "unknown_surface_id", ref])
        for frag in room.shell if not room.boundary else []:
            if not frag.matched:
                diagnostics.append([room.name, "unmatched_shell_face", frag.label])
        for frag in room.boundary:
            if not frag.matched:
                diagnostics.append([room.name, "unmatched_boundary", frag.label])
            elif frag.ref and frag.ref not in frag.matched:
                diagnostics.append([room.name, "boundary_ref_conflict", f"{frag.label}: {frag.ref} / {sorted(frag.matched)}"])
    return dict(format="boundary-twins/1", root_length_unit=root_unit, shell_default_unit=shell_unit,
                gbxml_version=version, settings=dict(plane_m=opts.plane_m, angle_deg=opts.angle_deg,
                area_m2=opts.area_m2, shell_default=opts.shell_default), spaces=sorted(rooms),
                summary=dict(sorted(Counter(x["status"] for x in records).items())),
                surfaces=records, diagnostics=diagnostics, exchange_overlaps=overlaps, exchange_area=exchange_area)
