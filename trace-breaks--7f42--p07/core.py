"""Read GPX 1.1 and classify adjacent track points without moving them."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, MAX_EMAX, MIN_EMIN, localcontext
from hashlib import sha256
import math
import re

from lxml import etree

NS = "{http://www.topografix.com/GPX/1/1}"
EARTH_RADIUS_M = 6371008.8
FORMAT = "trace-breaks/2"
LEGACY_FORMAT = "trace-breaks/1"
DECIMAL_SECONDS = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")

STAMP = re.compile(r"(\d{4}-\d{2}-\d{2}T\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)$", re.ASCII)


def parse(data):
    parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True,
                             remove_blank_text=False, strip_cdata=False)
    root = etree.fromstring(data, parser)
    if root.getroottree().docinfo.doctype:
        raise ValueError("DOCTYPE declarations are unsupported")
    if root.tag != NS + "gpx" or root.get("version") != "1.1":
        raise ValueError("expected a GPX 1.1 document in the Topografix 1.1 namespace")
    return root


def coordinates(node, position):
    try:
        lat, lon = (float(node.attrib[k]) for k in ("lat", "lon"))
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except (ValueError, KeyError):
        pass
    raise ValueError(f"{position}: invalid track point coordinates")


def distance(a, b):
    lat1, lat2 = math.radians(a[0]), math.radians(b[0])
    dlat = math.radians(b[0] - a[0])
    dlon = math.radians(math.remainder(b[1] - a[1], 360))
    half_chord = math.sin(dlat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2)**2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(min(1, max(0, half_chord))))


def seconds_limit(value):
    text = str(value)
    if DECIMAL_SECONDS.fullmatch(text):
        try:
            number = Decimal(text)
            if number.is_finite() and number >= 0:
                return number
        except InvalidOperation:
            pass
    raise ValueError("seconds must be a finite nonnegative decimal")


def exact_sum(left, right):
    # Cover every place from the highest input digit down to the finest input
    # exponent, with one extra digit for a carry. Decimal's default is 28 digits.
    finest = min(left.as_tuple().exponent, right.as_tuple().exponent)
    highest = max(left.adjusted(), right.adjusted())
    with localcontext() as ctx:
        ctx.prec = highest - finest + 2
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        return left + right


def instant(raw):
    """Return UTC epoch seconds or a reason an instant cannot be compared."""
    if raw is None:
        return None, "missing-time"
    match = STAMP.fullmatch(raw.strip())
    if match is None:
        return None, "invalid-or-unzoned-time"
    whole, fraction, zone = match.groups()
    if zone != 'Z':
        hours, minutes = map(int, zone[1:].split(':'))
        if minutes >= 60 or hours > 14 or hours == 14 and minutes:
            return None, "invalid-or-unzoned-time"
    day_offset = 0
    if whole[11:13] == "24":
        if whole[11:] != "24:00:00" or (fraction and any(digit != "0" for digit in fraction[1:])):
            return None, "invalid-or-unzoned-time"
        # XSD permits hour 24 only at the exact end of the local calendar day.
        whole = whole[:11] + "00:00:00"
        day_offset = 86400
    try:
        moment = datetime.fromisoformat(whole + ("+00:00" if zone == "Z" else zone))
        interval = moment - datetime(1970, 1, 1, tzinfo=timezone.utc)
        seconds = Decimal(interval.days * 86400 + interval.seconds + day_offset)
        if fraction:
            seconds = exact_sum(seconds, Decimal(fraction))
        return seconds, None
    except ValueError:
        return None, "invalid-or-unzoned-time"


def analyze(root, data, seconds, meters, match="either"):
    seconds = seconds_limit(seconds)
    meters = float(meters)
    if not math.isfinite(meters) or meters < 0:
        raise ValueError("meters must be a finite nonnegative number")
    if match not in ("either", "both"):
        raise ValueError("threshold match must be either or both")
    events, warnings, tracks = [], [], []
    for ti, track in enumerate(root.findall(NS + "trk"), 1):
        info = {"name": track.findtext(NS + "name"), "segments": []}
        tracks.append(info)
        for si, segment in enumerate(track.findall(NS + "trkseg"), 1):
            prefix = f"T{ti}.S{si}"
            points = segment.findall(NS + "trkpt")
            locked = bool(segment.attrib) or any(
                isinstance(child.tag, str) and child.tag != NS + "trkpt" for child in segment)
            info["segments"].append({"points": len(points), "retain_segment": locked})
            previous = None
            for pi, point in enumerate(points, 1):
                key = f"{prefix}.P{pi}"
                coord = coordinates(point, key)
                time_node = point.find(NS + "time")
                raw_time = "".join(time_node.itertext()) if time_node is not None else None
                t, problem = instant(raw_time)
                if time_node is not None and any(isinstance(child.tag, str) for child in time_node):
                    t, problem = None, "invalid-or-unzoned-time"
                if problem:
                    warnings.append({"point": key, "reason": problem})
                desc = {"lat": point.get("lat"), "lon": point.get("lon"), "time": raw_time}
                if previous is not None:
                    last_coord, last_t, last_desc = previous
                    m = distance(last_coord, coord)
                    elapsed = exact_sum(t, last_t.copy_negate()) if t is not None and last_t is not None else None
                    reasons = []
                    if elapsed is not None and elapsed < 0:
                        reasons.append("clock-reversed")
                    if elapsed is not None and elapsed > seconds:
                        reasons.append("time-gap")
                    if m > meters:
                        reasons.append("distance-gap")
                    # A reversed clock is always reviewable. The optional joint rule
                    # requires positive evidence from both ordinary thresholds.
                    matched = bool(reasons) if match == "either" else (
                        "clock-reversed" in reasons or ("time-gap" in reasons and "distance-gap" in reasons))
                    if matched:
                        events.append({"id": key, "before": last_desc, "after": desc,
                                       "distance_m": m, "elapsed_s": str(elapsed) if elapsed is not None else None,
                                       "reasons": reasons, "retain_segment": locked,
                                       "decision": "keep" if locked else None})
                previous = coord, t, desc
    return {"format": FORMAT, "source_sha256": sha256(data).hexdigest(),
            "policy": {"seconds": str(seconds), "meters": meters, "comparison": "strictly-greater",
                       "earth_radius_m": EARTH_RADIUS_M, "match": match},
            "tracks": tracks, "warnings": warnings, "candidates": events}
