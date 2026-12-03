"""Read a 2D ST 429-7:2006 Composition Playlist. All timeline arithmetic is rational."""
import argparse
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

NS = "http://www.smpte-ra.org/schemas/429-7/2006/CPL"
STANDARD = NS + "#standard-markers"
KINDS = NS + "#standard-content"
LIMIT = 4 * 1024 * 1024
LABELS = {"FFOC": "First content", "LFOC": "Last content", "FFEC": "End credits begin",
          "LFEC": "End credits end", "FFMC": "Moving credits begin", "LFMC": "Moving credits end",
          "FFTC": "Title credits begin", "LFTC": "Title credits end", "FFOI": "Intermission begins",
          "LFOI": "Intermission ends", "FFOB": "Ratings band begins", "LFOB": "Ratings band ends"}

class CardError(ValueError):
    pass

def q(tag):
    return f"{{{NS}}}{tag}"

def one(node, name, optional=False):
    found = node.findall(q(name))
    if not found and optional:
        return None
    if len(found) != 1:
        raise CardError(f"Expected one {name}, found {len(found)}")
    return found[0]

def field(node, name, default=None):
    child = one(node, name, optional=default is not None)
    if child is None:
        return default
    value = (child.text or "").strip()
    if not value and name == "AnnotationText" and default is not None:
        return default
    if not value:
        raise CardError(f"Empty {name}")
    return value

def number(value, name):
    if not re.fullmatch(r"[0-9]{1,18}", value):
        raise CardError(f"Invalid {name} (expected up to 18 decimal digits)")
    return int(value)

def rate(node):
    parts = field(node, "EditRate").split()
    if len(parts) != 2:
        raise CardError("EditRate must contain a numerator and denominator")
    n, d = (number(part, "EditRate") for part in parts)
    if not n or not d:
        raise CardError("EditRate must be positive")
    return Fraction(n, d)

def clock_start(value):
    if not value:
        return None, None
    m = re.fullmatch(r"(?:(\d{4}-\d{2}-\d{2})[T ])?([01]\d|2[0-3]):([0-5]\d):([0-5]\d)(\.\d{1,6})?", value)
    if not m:
        raise CardError("Use HH:MM:SS or YYYY-MM-DDTHH:MM:SS (optional fractional seconds)")
    day, h, mi, s, sub = m.groups()
    try:
        return (date.fromisoformat(day) if day else None,
                int(h) * 3600 + int(mi) * 60 + int(s) + Fraction(sub or 0))
    except ValueError as error:
        raise CardError("Invalid show date") from error

def stamp(seconds):
    milliseconds = seconds * 1000 // 1
    total, ms = divmod(milliseconds, 1000)
    hours, rest = divmod(total, 3600)
    minutes, sec = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{sec:02}" + (f".{ms:03}" if ms else "")

def wall_clock(start, elapsed):
    day, offset = start
    if offset is None:
        return None
    shift, clock = divmod(offset + elapsed, 86400)
    try:
        calendar = (day + timedelta(days=shift)).isoformat() if day else None
    except OverflowError as error:
        raise CardError("Show time is outside the supported calendar") from error
    return {"time": stamp(clock), "day": shift, "date": calendar}

def markers(asset, picture, base, start, legacy, warn):
    marker_rate = rate(asset)
    intrinsic = number(field(asset, "IntrinsicDuration"), "marker IntrinsicDuration")
    marker_id = field(asset, "Id")
    trimmed = any(one(asset, k, True) is not None for k in ("EntryPoint", "Duration"))
    if trimmed and not legacy:
        warn("marker-trim-unsupported", "MainMarkers contains EntryPoint or Duration. Track excluded. Inspect the source or enable legacy trim.")
        return []
    entry = number(field(asset, "EntryPoint", "0"), "marker EntryPoint")
    if trimmed:
        if entry > intrinsic:
            raise CardError("Marker EntryPoint exceeds IntrinsicDuration")
        duration = number(field(asset, "Duration", str(intrinsic - entry)), "marker Duration")
        if entry + duration > intrinsic:
            raise CardError("Marker trim exceeds IntrinsicDuration")
        warn("marker-trim-legacy", "Applied nonstandard marker trim from this track's own EntryPoint.")
    elif intrinsic / marker_rate > picture["seconds"]:
        warn("marker-length", "Marker IntrinsicDuration exceeds reel duration.")
    if marker_rate != picture["rate"]:
        warn("rate-mismatch", "Marker and picture rates differ. Inspect rational conversion before use.")
    result = []
    for i, event in enumerate(one(asset, "MarkerList").findall(q("Marker")), 1):
        try:
            label = field(event, "Label")
            scope = one(event, "Label").get("scope", STANDARD)
            offset = number(field(event, "Offset"), "Offset")
            annotation = field(event, "AnnotationText", "")
            rel = (offset - entry) / marker_rate
            if offset > intrinsic or (trimmed and not entry <= offset < entry + duration):
                raise CardError("Offset outside marker asset or its declared trim")
            if not 0 <= rel < picture["seconds"]:
                raise CardError("Offset outside picture playback interval")
            source = picture["entry"] + rel * picture["rate"]
            if source.denominator != 1:
                warn("fractional-picture", f"Marker {i} ({label}) lies between picture edit units.")
            if scope == STANDARD and label not in LABELS:
                warn("unknown-label", f"Marker {i} uses an unknown standard label {label}.")
            elapsed = base + rel
            result.append(dict(ordinal=i, label=label, scope=scope, annotation=annotation, marker_id=marker_id,
                               marker_offset=offset, marker_entry=entry, marker_rate=str(marker_rate),
                               reel_seconds=str(rel), picture_unit=str(source), composition_seconds=str(elapsed),
                               composition_time=stamp(elapsed), wall=wall_clock(start, elapsed)))
        except CardError as error:
            warn("marker-excluded", f"Marker {i}: {error}")
    return sorted(result, key=lambda row: Fraction(row["reel_seconds"]))

def parse(data, show_start="", legacy=False):
    if len(data) > LIMIT:
        raise CardError("CPL exceeds 4 MiB")
    # This utility accepts UTF-8 documents only. Reject DTDs before XML decoding.
    try:
        xml = data.decode("utf-8-sig")
        if "\0" in xml or "<!DOCTYPE" in xml:
            raise CardError("Use UTF-8 XML without a document type declaration")
        doc = ET.fromstring(xml)
    except (UnicodeError, ET.ParseError) as error:
        raise CardError(f"Invalid UTF-8 XML: {error}") from error
    if doc.tag != q("CompositionPlaylist"):
        raise CardError("Expected an ST 429-7:2006 CompositionPlaylist namespace")
    start = clock_start(show_start)
    base = Fraction(0)
    notes, reels, labels = [], [], Counter()
    cpl_id = field(doc, "Id")
    title = field(doc, "ContentTitleText")
    kind = one(doc, "ContentKind", True)
    for index, reel in enumerate(one(doc, "ReelList").findall(q("Reel")), 1):
        def warn(code, message):
            notes.append(dict(reel=index, code=code, message=message))
        try:
            rid = field(reel, "Id")
            assets = one(reel, "AssetList")
            if any(a.tag.rsplit("}", 1)[-1] == "MainStereoscopicPicture" for a in assets):
                raise CardError("Stereoscopic picture is outside this 2D profile")
            pic = one(assets, "MainPicture")
            p = dict(id=field(pic, "Id"), rate=rate(pic),
                     entry=number(field(pic, "EntryPoint", "0"), "picture EntryPoint"),
                     intrinsic=number(field(pic, "IntrinsicDuration"), "picture IntrinsicDuration"))
            if p["entry"] > p["intrinsic"]:
                raise CardError("Picture EntryPoint exceeds IntrinsicDuration")
            remaining = p["intrinsic"] - p["entry"]
            derived = one(pic, "Duration", True) is None
            duration = number(field(pic, "Duration", str(remaining)), "picture Duration")
            if not 0 < duration <= remaining:
                raise CardError("Picture Duration is empty or exceeds available picture")
            p["seconds"] = duration / p["rate"]
            if derived:
                warn("picture-derived", "Picture Duration absent. Using IntrinsicDuration minus EntryPoint (ST 429-7 fallback).")
            tracks = assets.findall(q("MainMarkers"))
            events = []
            if len(tracks) == 1:
                try:
                    events = markers(tracks[0], p, base, start, legacy, warn)
                except CardError as error:
                    warn("marker-track-excluded", str(error))
            elif len(tracks) > 1:
                warn("marker-track-ambiguous", "Multiple MainMarkers assets. Track selection is ambiguous.")
            else:
                warn("no-markers", "No MainMarkers in this reel.")
            for row in events:
                row["reel_id"] = rid
                row["picture_id"] = p["id"]
                labels[row["scope"], row["label"]] += 1
            reels.append(dict(index=index, id=rid, name=field(reel, "AnnotationText", f"Reel {index}"),
                              start_seconds=str(base), duration_seconds=str(p["seconds"]), picture_id=p["id"],
                              picture_rate=str(p["rate"]), picture_entry=p["entry"], picture_intrinsic=p["intrinsic"],
                              picture_duration=duration, duration_basis="IntrinsicDuration - EntryPoint" if derived else "Duration",
                              markers=events))
            base += p["seconds"]
        except CardError as error:
            raise CardError(f"Reel {index}: {error}") from error
    if not reels:
        raise CardError("No reels in playlist")
    for (scope, label), count in labels.items():
        if count > 1:
            notes.append(dict(reel=None, code="duplicate-label", message=f"{label} ({scope}) occurs {count} times; all occurrences retained."))
    if kind is not None and kind.get("scope", KINDS) == KINDS and (kind.text or "").strip() == "feature":
        for label in ("FFEC", "FFMC"):
            if (STANDARD, label) not in labels:
                notes.append(dict(reel=None, code="missing-credit", message=f"No playable standard {label} found. Check credits manually."))
    return dict(title=title, cpl_id=cpl_id, show_start=show_start or None, duration_seconds=str(base),
                duration_time=stamp(base), legacy=legacy, reels=reels, diagnostics=notes)

def wall_text(wall):
    if wall is None:
        return "—"
    suffix = f" (+{wall['day']}d)" if wall["day"] else ""
    return (wall["date"] + " " if wall["date"] else "") + wall["time"] + suffix

def text_card(card):
    lines = [card["title"], "CPL " + card["cpl_id"], "Show start " + (card["show_start"] or "—")]
    for reel in card["reels"]:
        lines += ["", f"Reel {reel['index']} · {reel['name']} · {reel['id']}",
                  f"Picture {reel['picture_duration']} units ({reel['duration_basis']}); source in {reel['picture_entry']}."]
        for r in reel["markers"]:
            lines.append(f"{wall_text(r['wall'])}   {r['composition_time']} elapsed   {r['label']} [{r['scope']}]   source {r['picture_unit']}")
    for d in card["diagnostics"]:
        lines.append(f"Check {d['reel'] or 'CPL'} / {d['code']}: {d['message']}")
    return "\n".join(lines)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cpl", type=Path)
    parser.add_argument("--previous", type=Path, help="Compare the previous CPL with the positional (revised) CPL")
    parser.add_argument("--start", default="", help="HH:MM:SS or YYYY-MM-DDTHH:MM:SS")
    parser.add_argument("--legacy-marker-trim", action="store_true")
    parser.add_argument("--format", choices=["text", "json", "html"], default="text")
    args = parser.parse_args()
    try:
        with args.cpl.open("rb") as f:
            card = parse(f.read(LIMIT + 1), args.start, args.legacy_marker_trim)
        if args.previous:
            from revision import compare, text_comparison
            with args.previous.open("rb") as f:
                previous = parse(f.read(LIMIT + 1), args.start, args.legacy_marker_trim)
            report = compare(previous, card)
            if args.format == "json":
                print(json.dumps(report, ensure_ascii=False, indent=2))
            elif args.format == "html":
                from booth import comparison_page
                print(comparison_page(report))
            else:
                print(text_comparison(report))
        elif args.format == "html":
            from booth import report_page
            print(report_page(card))
        elif args.format == "json":
            print(json.dumps(card, ensure_ascii=False, indent=2))
        else:
            print(text_card(card))
    except (CardError, OSError) as error:
        parser.exit(2, f"cuecard: {error}\n")

if __name__ == "__main__":
    main()
