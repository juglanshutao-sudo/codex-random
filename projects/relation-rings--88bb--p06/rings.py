#!/usr/bin/env python3
"""Assemble and audit local OSM multipolygon and boundary relations."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

try:
    from osgeo import gdal, ogr
except ImportError:
    sys.exit("Relation Rings needs Python GDAL with GEOS. See README.md for installation.")

from stitch import assemble


@dataclass
class Ring:
    way_ids: list
    points: list
    shape: object
    node_ids: set
    edges: set


def read_osm(path):
    nodes, ways, relations = {}, {}, {}
    groups = {"node": nodes, "way": ways, "relation": relations}
    with path.open("rb") as source:
        parser = ET.iterparse(source, events=("start", "end"))
        _, root = next(parser)
        if root.tag != "osm" or root.get("version") != "0.6":
            raise ValueError("expected an OSM 0.6 snapshot (<osm version=\"0.6\">)")
        for event, elem in parser:
            if event != "end" or elem.tag not in groups:
                continue
            table = groups[elem.tag]
            try:
                if elem.get("visible") == "false" or elem.get("action") == "delete":
                    continue
                identifier = int(elem.attrib["id"])
                if identifier in table:
                    raise ValueError(f"duplicate {elem.tag} {identifier} in snapshot")
                if elem.tag == "node":
                    lon, lat = float(elem.attrib["lon"]), float(elem.attrib["lat"])
                    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
                        raise ValueError(f"node {identifier} has invalid WGS84 coordinates")
                    table[identifier] = (lon, lat)
                if elem.tag == "way":
                    table[identifier] = [int(nd.attrib["ref"]) for nd in elem.findall("nd")]
                if elem.tag == "relation":
                    tags = {t.attrib["k"]: t.attrib["v"] for t in elem.findall("tag")}
                    members = [(m.attrib["type"], int(m.attrib["ref"]), m.get("role", ""))
                               for m in elem.findall("member")]
                    table[identifier] = (tags, members)
            finally:
                elem.clear()
                root.clear()
    return nodes, ways, relations


def as_polygon(points):
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in points:
        ring.AddPoint_2D(x, y)
    poly = ogr.Geometry(ogr.wkbPolygon)
    poly.AddGeometry(ring)
    return poly


def validity(shape):
    gdal.ErrorReset()
    with gdal.quiet_errors():
        if shape.IsValid():
            return None
        return gdal.GetLastErrorMsg() or "invalid polygon topology"


def winding(points, outer):
    x0, y0 = points[0]
    area2 = math.fsum((a[0] - x0) * (b[1] - y0) - (b[0] - x0) * (a[1] - y0)
                      for a, b in zip(points, points[1:]))
    vertices = points[:-1] if (area2 > 0) == outer else points[-2::-1]
    i = min(range(len(vertices)), key=vertices.__getitem__)
    return vertices[i:] + vertices[:i+1]


def feature(geometry, properties, identifier=None):
    result = {"type": "Feature", "geometry": geometry, "properties": properties}
    if identifier is not None:
        result["id"] = identifier
    return result



def endpoint_context(issues):
    """Different OSM failures can put two gap symbols at the same position."""
    by_node = defaultdict(list)
    by_point = defaultdict(set)
    for issue in issues:
        if issue["code"] == "open_endpoint":
            by_node[issue["node_id"]].append(issue)
            by_point[issue["point"]].add(issue["node_id"])
    for node, incidents in by_node.items():
        for issue in incidents:
            peers = [ref for other in incidents if other["role"] != issue["role"]
                     for ref in other["way_ids"]]
            if peers:
                issue["other_role_way_ids"] = sorted(peers)
            aliases = by_point[issue["point"]] - {node}
            if aliases:
                issue["coincident_node_ids"] = sorted(aliases)


def contact_parts(geometry):
    """Flatten GEOS boundary intersections into individual points or lines."""
    if geometry.GetGeometryName() in {"POINT", "LINESTRING"}:
        yield geometry
    else:
        for i in range(geometry.GetGeometryCount()):
            yield from contact_parts(geometry.GetGeometryRef(i))


def unshared_contacts(rings, nodes):
    """Point and edge contacts must use common OSM node identities."""
    defects = []
    for i, first in enumerate(rings):
        left, right, bottom, top = first.shape.GetEnvelope()
        for second in rings[i+1:]:
            west, east, south, north = second.shape.GetEnvelope()
            if east < left or right < west or north < bottom or top < south:
                continue
            contacts = first.shape.Boundary().Intersection(second.shape.Boundary())
            if contacts.IsEmpty():
                continue
            shared = {nodes[n] for n in first.node_ids & second.node_ids}
            edges = {tuple(sorted((nodes[a], nodes[b]))) for a, b in first.edges & second.edges}
            for part in contact_parts(contacts):
                way_ids = sorted(first.way_ids + second.way_ids)
                if part.GetGeometryName() == "POINT":
                    point = part.GetPoint_2D()
                    if point not in shared:
                        defects.append(dict(code="contact_without_shared_node", point=point,
                                            way_ids=way_ids))
                else:
                    for j in range(1, part.GetPointCount()):
                        a, b = part.GetPoint_2D(j-1), part.GetPoint_2D(j)
                        if tuple(sorted((a, b))) not in edges:
                            defects.append(dict(code="contact_without_shared_edge",
                                                point=a, segment=[a, b], way_ids=way_ids))
    return defects


def polygon_parts(outer, holes):
    """Dissolve adjacent holes only when their interiors are disjoint."""
    attached = as_polygon(outer.points)
    all_holes = ogr.Geometry(ogr.wkbMultiPolygon)
    for hole in holes:
        all_holes.AddGeometry(hole.shape)
        attached.AddGeometry(hole.shape.GetGeometryRef(0))
    # The common case has valid direct OGC encoding, including point contacts.
    if not holes or validity(attached) is None:
        return [attached]
    edges_seen = set()
    shared_edge = False
    for hole in holes:
        shared_edge |= bool(edges_seen & hole.edges)
        edges_seen.update(hole.edges)
    if not shared_edge:
        return [attached]
    boundary = outer.shape.Boundary()
    for i, hole in enumerate(holes):
        shell_contact = boundary.Intersection(hole.shape.Boundary())
        if not shell_contact.IsEmpty() and shell_contact.GetDimension() == 1:
            return [attached]  # Restrict this conversion to contacts between holes.
        for other in holes[i+1:]:
            intersection = hole.shape.Intersection(other.shape)
            if intersection.GetDimension() == 2 and not intersection.IsEmpty():
                return [attached]  # Overlap or containment cannot be dissolved safely.
    difference = outer.shape.Difference(all_holes.UnionCascaded())
    if difference.GetGeometryName() == "POLYGON":
        return [difference]
    return [difference.GetGeometryRef(i).Clone() for i in range(difference.GetGeometryCount())]


def polygon_coordinates(poly):
    rings = [winding([poly.GetGeometryRef(i).GetPoint_2D(j)
                      for j in range(poly.GetGeometryRef(i).GetPointCount())], i == 0)
             for i in range(poly.GetGeometryCount())]
    return [rings[0]] + sorted(rings[1:])


def audit(rid, relation, nodes, ways):
    tags, members = relation
    issues = []
    grouped = {"outer": {}, "inner": {}}
    seen = set()
    ignored = []
    for kind, ref, role in members:
        if tags["type"] == "boundary" and (kind, role) in {
            ("node", "admin_centre"), ("node", "label"), ("relation", "subarea")
        }:
            ignored.append({"type": kind, "ref": ref, "role": role})
            continue
        if kind != "way" or role not in grouped:
            issues.append(dict(code="unsupported_member", member_type=kind, ref=ref, role=role))
            continue
        if ref in seen:
            issues.append(dict(code="duplicate_member", way_ids=[ref], role=role))
            continue
        seen.add(ref)
        if ref not in ways:
            issues.append(dict(code="missing_way", way_ids=[ref], role=role))
            continue
        path = ways[ref]
        missing = sorted(set(path).difference(nodes))
        if missing:
            issues.append(dict(code="missing_nodes", way_ids=[ref], node_ids=missing, role=role))
        elif len(path) < 2:
            issues.append(dict(code="short_way", way_ids=[ref], role=role))
        else:
            grouped[role][ref] = path
    if not grouped["outer"] and not issues:
        issues.append(dict(code="missing_outer"))

    rings = {"outer": [], "inner": []}
    for role, parts in grouped.items():
        walks, defects = assemble(parts)
        for nid, refs in defects:
            issues.append(dict(code="open_endpoint" if len(refs) == 1 else "branch_endpoint",
                               role=role, node_id=nid, point=nodes[nid], way_ids=refs))
        for walk, ids in walks:
            points = [nodes[n] for n in walk]
            if len(set(points)) < 3 or any(a == b for a, b in zip(points, points[1:])):
                issues.append(dict(code="degenerate_ring", role=role, way_ids=ids))
                continue
            if any(abs(a[0]-b[0]) >= 180 for a, b in zip(points, points[1:])):
                issues.append(dict(code="unsupported_antimeridian", role=role, way_ids=ids))
                continue
            shape = as_polygon(points)
            invalid = validity(shape)
            if invalid:
                issues.append(dict(code="invalid_ring", role=role, way_ids=ids, reason=invalid))
                continue
            rings[role].append(Ring(ids, winding(points, role == "outer"), shape, set(walk),
                                    {tuple(sorted(edge)) for edge in zip(walk, walk[1:])}))

    endpoint_context(issues)
    shells = sorted(rings["outer"], key=lambda ring: ring.points)
    holes = [[] for _ in shells]
    for inner in sorted(rings["inner"], key=lambda ring: ring.points):
        owners = [(outer.shape.GetArea(), index) for index, outer in enumerate(shells)
                  if outer.shape.Contains(inner.shape)]
        if owners:
            holes[min(owners)[1]].append(inner)
        else:
            issues.append(dict(code="uncontained_inner", way_ids=inner.way_ids))
    traces, coordinates = [], []
    multi = ogr.Geometry(ogr.wkbMultiPolygon)
    for outer, assigned in zip(shells, holes):
        for poly in polygon_parts(outer, assigned):
            multi.AddGeometry(poly)
            coordinates.append(polygon_coordinates(poly))
        traces.append({"outer": outer.way_ids, "inner": [h.way_ids for h in assigned]})
    coordinates.sort()
    if coordinates:
        invalid = validity(multi)
        if invalid:
            issues.append(dict(code="invalid_multipolygon", reason=invalid))
        else:
            issues.extend(unshared_contacts(rings["outer"] + rings["inner"], nodes))
    record = dict(relation_id=rid, name=tags.get("name"), member_count=len(members),
                  status="rejected" if issues else "exported", issues=issues,
                  rings=traces, auxiliary_members=ignored)
    geometry = {"type": "MultiPolygon", "coordinates": coordinates}
    area = None if issues else feature(geometry, {"relation_id": rid, "tags": tags}, f"relation/{rid}")
    return area, record


def convert(source, output, selected):
    nodes, ways, relations = read_osm(source)
    eligible = {rid for rid, (tags, _) in relations.items() if tags.get("type") in {"multipolygon", "boundary"}}
    selected = set(selected) if selected else eligible
    missing = selected - eligible
    if missing:
        raise ValueError(f"missing or unsupported relation IDs: {sorted(missing)}")
    if not selected:
        raise ValueError("no multipolygon or boundary relations in this snapshot")
    areas, records, markers = [], [], []
    for rid in sorted(selected):
        area, record = audit(rid, relations[rid], nodes, ways)
        records.append(record)
        if area:
            areas.append(area)
        for issue in record["issues"]:
            if "point" in issue:
                markers.append(feature({"type": "Point", "coordinates": issue["point"]},
                                       {"relation_id": rid, **{k:v for k,v in issue.items() if k != "point"}}))
    summary = {"selected": len(selected), "exported": len(areas), "rejected": len(selected)-len(areas)}
    result_files = {"areas.geojson": {"type":"FeatureCollection", "features":areas},
                    "issues.geojson": {"type":"FeatureCollection", "features":markers},
                    "report.json": {"schema_version":1, "summary":summary, "relations":records}}
    if output.exists():
        raise ValueError(f"output directory already exists: {output}; choose a new directory")
    with tempfile.TemporaryDirectory(dir=output.parent) as working:
        staging = Path(working) / "bundle"
        staging.mkdir()
        for filename, payload in result_files.items():
            (staging / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2,
                                                      allow_nan=False) + "\n", encoding="utf-8")
        staging.rename(output)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="OSM XML 0.6 snapshot")
    parser.add_argument("output", type=Path, help="new bundle directory inside an existing parent")
    parser.add_argument("--relation", action="append", type=int, help="limit to this relation ID (repeatable)")
    args = parser.parse_args()
    try:
        summary = convert(args.input, args.output, args.relation)
    except (ET.ParseError, OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.exit(2, f"relation-rings: {exc}\n")
    print(f'{summary["exported"]}/{summary["selected"]} exported; {summary["rejected"]} rejected → {args.output}')
    return 1 if summary["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
