"""Share a minimal GPX containing only geometry outside protected circles."""
import argparse
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

from geometry import Zone, clip
from audit import audit

GPX = "http://www.topografix.com/GPX/1/1"
NAMESPACES = {GPX, "http://www.topografix.com/GPX/1/0"}
LIMIT = 32 * 1024 * 1024


class TrackTree(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ValueError("document types are not supported")


def read_xml(source):
    with source.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("input exceeds 32 MiB limit")
    return ET.fromstring(data, parser=ET.XMLParser(target=TrackTree()))


def get_coordinate(node):
    try:
        lat, lon = (float(node.attrib[k]) for k in ("lat", "lon"))
    except (KeyError, ValueError):
        raise ValueError("invalid track point coordinate") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("invalid track point coordinate")
    return lat, lon


def cut_segment(points, zones):
    if len(points) == 1:
        if all(z.visible(points[0]) for z in zones):
            yield points
        return
    current = []
    for a, b in zip(points, points[1:]):
        pieces = clip(a, b, zones)
        for start, end in pieces:
            if current and current[-1] != start:
                yield current
                current = []
            if not current:
                current.append(start)
            if end != current[-1]:
                current.append(end)
        if current and (not pieces or pieces[-1][1] != b):
            yield current
            current = []
    if current:
        yield current


def write_atomic(output, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        os.replace(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def publish(source, output, zones):
    if source.resolve() == output.resolve() or (output.exists() and source.samefile(output)):
        raise ValueError("input and output must be different files")
    root = read_xml(source)
    namespace, _, local = root.tag.rpartition("}")
    if local != "gpx" or namespace[1:] not in NAMESPACES:
        raise ValueError("expected GPX 1.0 or 1.1 with a standard namespace")
    ns = namespace + "}"
    target = ET.Element("gpx", xmlns=GPX, version="1.1", creator="Trail Veil")
    stats = dict(source_segments=0, source_points=0, published_tracks=0, published_points=0)
    for track in root.findall(ns+"trk"):
        for segment in track.findall(ns+"trkseg"):
            points = [get_coordinate(node) for node in segment.findall(ns+"trkpt")]
            stats["source_segments"] += 1
            stats["source_points"] += len(points)
            for fragment in cut_segment(points, zones):
                # One track per fragment also preserves gaps in single-segment readers.
                seg = ET.SubElement(ET.SubElement(target, "trk"), "trkseg")
                for lat, lon in fragment:
                    longitude = f"{lon:.8f}"
                    if longitude == "180.00000000":
                        longitude = "-180.00000000"
                    ET.SubElement(seg, "trkpt", lat=f"{lat:.8f}", lon=longitude)
                stats["published_tracks"] += 1
                stats["published_points"] += len(fragment)
    if not stats["source_points"]:
        raise ValueError("no GPX track points found; routes and waypoints are unsupported")
    ET.indent(target)
    data = ET.tostring(target, encoding="utf-8", xml_declaration=True) + b"\n"
    audit(io.BytesIO(data), zones)
    write_atomic(output, data)
    return stats


def load_zones(config):
    with config.open("rb") as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError("zone file exceeds 64 KiB")
    try:
        rows = json.loads(data)
        if not isinstance(rows, list) or not rows:
            raise ValueError()
        zones = []
        for row in rows:
            if (not isinstance(row, list) or len(row) != 3
                    or any(type(value) not in (int,float) for value in row)):
                raise ValueError()
            zones.append(Zone(*row))
    except (ValueError, UnicodeError, OverflowError, RecursionError):
        raise ValueError("invalid zone file; expected an array of [latitude,longitude,radius_m]") from None
    return zones


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify", action="store_true", help="audit an existing published GPX without writing")
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path, nargs="?")
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--zone", action="append", nargs=3, type=float, metavar=("LAT","LON","METRES"))
    group.add_argument("--zones-file", type=Path, help="read a local JSON array of [lat,lon,radius_m] circles")
    args = cli.parse_args()
    if args.verify == bool(args.output):
        cli.error("supply an output when publishing and omit it when verifying")
    try:
        zones = load_zones(args.zones_file) if args.zones_file else [Zone(*z) for z in args.zone]
        if args.verify:
            with args.source.open("rb") as stream:
                stats = audit(stream, zones)
        else:
            if args.zones_file and args.output.exists() and args.output.samefile(args.zones_file):
                raise ValueError("output must differ from the private zones file")
            stats = publish(args.source, args.output, zones)
    except (ET.ParseError, ValueError) as exc:
        print(f"trailveil: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"trailveil: {exc.strerror}", file=sys.stderr)
        return 2
    print(json.dumps(stats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
