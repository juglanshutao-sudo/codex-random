"""Turn KML GX parallel arrays into time-stamped, discontinuous GPX tracks."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
import sys
import tempfile
from xml.parsers import expat
import xml.etree.ElementTree as ET

K = "{http://www.opengis.net/kml/2.2}"
X = "{http://www.google.com/kml/ext/2.2}"
G = "{http://www.topografix.com/GPX/1/1}"
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")
STAMP = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})")
ET.register_namespace("", G[1:-1])


def load_kml(path):
    """Build a namespace-aware tree and retain the physical start line of every tag."""
    builder = ET.TreeBuilder()
    lines = {}
    parser = expat.ParserCreate(namespace_separator="}")

    def name(tag):
        return "{" + tag if "}" in tag else tag

    def start(tag, attributes):
        element = builder.start(name(tag), {name(k): v for k, v in attributes.items()})
        lines[element] = parser.CurrentLineNumber

    def reject_doctype(*_):
        raise ValueError("DTD declarations are unsupported")

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda tag: builder.end(name(tag))
    parser.CharacterDataHandler = builder.data
    parser.StartDoctypeDeclHandler = reject_doctype
    with path.open("rb") as stream:
        parser.ParseFile(stream)
    root = builder.close()
    if root.tag != K + "kml":
        raise ValueError("expected a KML 2.2 root named kml")
    return root, lines


def utc_text(raw):
    match = STAMP.fullmatch(raw)
    if not match:
        raise ValueError("when-invalid")
    wall, fraction, zone = match.groups()
    try:
        end_of_day = wall[11:13] == "24"
        if end_of_day:
            if wall[11:] != "24:00:00" or any(c != "0" for c in (fraction or "")[1:]):
                raise ValueError
            wall = wall[:11] + "00:00:00"
        local = datetime.fromisoformat(wall)
        offset = timedelta()
        if zone != "Z":
            hours, minutes = map(int, zone[1:].split(":"))
            if minutes >= 60 or hours > 14 or (hours == 14 and minutes):
                raise ValueError
            offset = timedelta(hours=hours, minutes=minutes)
            if zone[0] == "-":
                offset = -offset
        # Apply rollover and offset together, since the intermediate local day
        # can exceed year 9999 even when the resulting UTC instant is in range.
        instant = local + (timedelta(days=int(end_of_day)) - offset)
        return instant.isoformat() + (fraction or "") + "Z"
    except (OverflowError, ValueError):
        raise ValueError("when-invalid") from None


def parse_coord(raw):
    parts = raw.split()
    if len(parts) not in (2, 3):
        raise ValueError("coord-arity")
    if any(len(p) > 128 or not NUMBER.fullmatch(p) for p in parts):
        raise ValueError("coord-number")
    try:
        values = list(map(Decimal, parts))
    except InvalidOperation:
        raise ValueError("coord-number") from None
    if any(v and abs(v.as_tuple().exponent) > 300 for v in values):
        raise ValueError("coord-number")
    lon, lat = values[:2]
    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        raise ValueError("coord-range")
    if lon == 180:
        values[0] = Decimal(-180)
    return [format(v, "f") if v else "0" for v in values]


def slot(nodes, index, lines, kind, decoder, issues):
    if index >= len(nodes):
        issues.append(kind + "-absent-at-ordinal")
        return None, None
    node = nodes[index]
    raw = (node.text or "").strip()
    record = {"line": lines[node], "raw": raw}
    if len(node):
        issues.append(kind + "-nested")
    elif not raw:
        issues.append(kind + "-empty")
    else:
        try:
            return record, decoder(raw)
        except ValueError as exc:
            issues.append(str(exc))
    return record, None


def altitude_mode(node, fallback):
    for tag in (K + "altitudeMode", X + "altitudeMode"):
        mode = node.find(tag)
        if mode is not None:
            return (mode.text or "").strip()
    return fallback


def geometry_groups(placemark):
    """Walk only geometry containers, leaving foreign metadata and model trees alone."""
    pending = list(reversed(placemark))
    while pending:
        node = pending.pop()
        if node.tag == K + "MultiGeometry":
            pending.extend(reversed(node))
        elif node.tag == X + "MultiTrack":
            yield node, node.findall(X + "Track"), altitude_mode(node, "clampToGround")
        elif node.tag == X + "Track":
            yield node, [node], "clampToGround"


def convert_segment(node, lines, track, group_index, mode, next_segment):
    times = node.findall(K + "when")
    coords = node.findall(X + "coord")
    equal = len(times) == len(coords)
    issues = []
    if not equal:
        issues.append("counts-differ")
    if not times and not coords:
        issues.append("empty-track")
    audit = {"line": lines[node], "id": node.get("id"), "altitude_mode": mode,
             "when_count": len(times), "coord_count": len(coords), "issues": issues, "rows": []}
    segment = None
    for i in range(max(len(times), len(coords))):
        problems = []
        time_field, stamp = slot(times, i, lines, "when", utc_text, problems)
        coord_field, location = slot(coords, i, lines, "coord", parse_coord, problems)
        row = {"slot": i + 1, "when": time_field, "coord": coord_field, "issues": problems, "output": None}
        audit["rows"].append(row)
        if problems or not equal:
            segment = None
            continue
        if segment is None:
            segment = ET.SubElement(track, G + "trkseg")
            next_segment += 1
        lon, lat, *ele = location
        point = ET.SubElement(segment, G + "trkpt", {"lat": lat, "lon": lon})
        if ele and mode == "absolute":
            ET.SubElement(point, G + "ele").text = ele[0]
        elif ele:
            row["elevation_omitted"] = mode or "unknown"
        ET.SubElement(point, G + "time").text = stamp
        row["output"] = [group_index, next_segment, len(segment)]
    return audit, next_segment


def convert(root, lines, source):
    document = ET.Element(G + "gpx", {"version": "1.1", "creator": "Track Twins"})
    tracks = []
    groups = []
    errors = Counter()
    total_segments = total_points = 0
    # Restrict the feature walk so a namespaced Placemark inside ExtendedData cannot add a track.
    features = [root]
    while features:
        pm = features.pop()
        if pm.tag in (K + "kml", K + "Document", K + "Folder"):
            features.extend(reversed([n for n in pm if n.tag in (K + "Document", K + "Folder", K + "Placemark")]))
            continue
        title = (pm.findtext(K + "name") or "").strip() or f"Placemark at line {lines[pm]}"
        for geometry, children, fallback_mode in geometry_groups(pm):
            group_id = len(groups) + 1
            group = {"index": group_id, "name": title, "line": lines[geometry],
                     "kind": geometry.tag.split("}")[1], "output_track": None, "issues": []}
            groups.append(group)
            if not children:
                group["issues"].append("empty-multitrack")
                errors.update(group["issues"])
                continue
            track = ET.Element(G + "trk")
            ET.SubElement(track, G + "name").text = title
            segments = 0
            for child_index, child in enumerate(children, 1):
                audit, segments = convert_segment(child, lines, track, len(document) + 1,
                                                  altitude_mode(child, fallback_mode), segments)
                audit.update(group=group_id, child=child_index)
                tracks.append(audit)
                errors.update(audit["issues"])
                for row in audit["rows"]:
                    errors.update(row["issues"])
                    total_points += row["output"] is not None
            if segments:
                group["output_track"] = len(document) + 1
                document.append(track)
                total_segments += segments
    if not groups:
        errors.update(["no-gx-tracks"])
    report = {"version": 1, "source": source, "summary": {"output_tracks": len(document),
              "segments": total_segments, "points": total_points, "issues": dict(errors)},
              "groups": groups, "tracks": tracks}
    return document, report


def export(source, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError("output directory already exists; choose a new directory")
    root, lines = load_kml(source)
    doc, report = convert(root, lines, source.name)
    del root, lines
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        bundle = Path(staging) / "result"
        bundle.mkdir()
        with (bundle / "audit.json").open("w", encoding="utf-8") as stream:
            json.dump(report, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        if len(doc):
            ET.indent(doc)
            ET.ElementTree(doc).write(bundle / "track.gpx", encoding="utf-8", xml_declaration=True)
        bundle.rename(destination)
    return report["summary"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="KML 2.2 file with GX tracks")
    parser.add_argument("destination", type=Path, help="new directory for audit.json and track.gpx")
    args = parser.parse_args()
    try:
        summary = export(args.input, args.destination)
    except (OSError, ValueError, expat.ExpatError) as exc:
        print(f"track-twins: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False))
    return 2 if summary["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
