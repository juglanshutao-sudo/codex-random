"""Verify serialized GPX structure and clearances without using the clipping solver."""
from math import atan2, hypot, pi
from xml.parsers import expat
import re

from geometry import EARTH, cross, dot, vec

NAMESPACE = "http://www.topografix.com/GPX/1/1"
LIMIT = 32 * 1024 * 1024
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")


def separation(a, b):
    return atan2(hypot(*cross(a,b)), dot(a,b))


def arc_distance(a, b, c):
    """Min angular distance to the minor arc, including both endpoints."""
    axis = cross(a,b)
    length = hypot(*axis)
    sweep = atan2(length, dot(a,b))
    if pi-sweep < 1e-8:
        raise ValueError("ambiguous near-antipodal edge")
    nearest = min(separation(a,c), separation(b,c))
    if sweep < 1e-13:
        return max(0, nearest-sweep) * EARTH
    normal = tuple(x/length for x in axis)
    # Along a minor arc the closest interior point occurs if c·p(t)
    # rises at the start and falls at the end. Otherwise an endpoint wins.
    if dot(c,cross(normal,a)) >= 0 and dot(c,cross(normal,b)) <= 0:
        nearest = atan2(abs(dot(c,normal)), hypot(*cross(c,normal)))
    return nearest * EARTH


def audit(stream, zones, limit=LIMIT):
    """Read an opened binary GPX. Report aggregate counts or first violation."""
    if not zones:
        raise ValueError("at least one zone is required")
    counts = dict(tracks=0, segments=0, points=0, edges=0, zones=len(zones))
    stack = []
    last = None

    def forbidden(*unused):
        raise ValueError("forbidden metadata or XML construct")

    def start(tag, attrs):
        nonlocal last
        allowed = ("gpx", "trk", "trkseg", "trkpt")
        if len(stack) >= len(allowed) or tag != allowed[len(stack)]:
            forbidden()
        stack.append(tag)
        if tag == "gpx":
            if attrs != dict(xmlns=NAMESPACE, version="1.1", creator="Trail Veil"):
                forbidden()
        elif tag == "trkpt":
            if set(attrs) != {"lat","lon"}:
                forbidden()
            if any(not DECIMAL.fullmatch(s) for s in attrs.values()):
                raise ValueError("invalid GPX decimal coordinate")
            lat, lon = float(attrs["lat"]), float(attrs["lon"])
            if not (-90 <= lat <= 90 and -180 <= lon < 180):
                raise ValueError("coordinate outside GPX 1.1 bounds")
            point = vec((lat,lon))
            counts["points"] += 1
            if last is not None:
                counts["edges"] += 1
            for index, z in enumerate(zones, 1):
                # Include a one-millimetre conservative numerical tolerance.
                if separation(point,z.center)*EARTH <= z.radius + 0.001:
                    raise ValueError(f'point {counts["points"]} intersects zone {index}')
                if last is not None and arc_distance(last,point,z.center) <= z.radius + 0.001:
                    raise ValueError(f'edge {counts["edges"]} intersects zone {index}')
            last = point
        else:
            if attrs:
                forbidden()
            if tag == "trk":
                counts["tracks"] += 1
            else:
                counts["segments"] += 1
                last = None

    def character_data(value):
        if value.strip(" \t\n\r"):
            forbidden()

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = lambda tag: stack.pop()
    parser.CharacterDataHandler = character_data
    parser.StartDoctypeDeclHandler = forbidden
    parser.CommentHandler = forbidden
    parser.ProcessingInstructionHandler = forbidden
    parser.StartCdataSectionHandler = forbidden
    size = 0
    try:
        while True:
            data = stream.read(65536)
            size += len(data)
            if size > limit:
                raise ValueError("audit file exceeds size limit")
            parser.Parse(data, not data)
            if not data:
                break
    except expat.ExpatError as exc:
        raise ValueError(f"malformed GPX at line {exc.lineno}, column {exc.offset}") from None
    return dict(verified=True, **counts)
