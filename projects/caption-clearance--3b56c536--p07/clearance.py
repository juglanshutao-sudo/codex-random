"""Plan horizontal WebVTT placement against time-bounded protected rectangles."""
import argparse
from dataclasses import dataclass
import html
import json
import math
import os
from pathlib import Path
import re
import sys
import subprocess
import tempfile
import unicodedata


STAMP = r"(?:\d{2,}:)?[0-5]\d:[0-5]\d\.\d{3}"
TIMES = re.compile(rf"^({STAMP})([ \t]+-->[ \t]+)({STAMP})([ \t].*)?$")
PERCENT = re.compile(r"\d+(?:\.\d+)?%")
SNAP = {"lower": "-1", "upper": "1"}
WIDTH = 1.0
PAD = 0.005
ROW = 0.065
STATE_LIMIT = 6000


def millis(stamp):
    parts = stamp.split(":")
    seconds, fraction = parts.pop().split(".")
    return (int(seconds) + 60 * int(parts.pop()) + (3600 * int(parts[0]) if parts else 0)) * 1000 + int(fraction)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def pct(value):
    if PERCENT.fullmatch(value) and 0 <= float(value[:-1]) <= 100:
        return float(value[:-1]) / 100
    raise ValueError("unsupported percentage")


def rectangle(value):
    if (not isinstance(value, list) or len(value) != 4 or
            any(type(c) not in (float, int) or not math.isfinite(c) for c in value) or
            not (0 <= value[0] < value[2] <= 1 and 0 <= value[1] < value[3] <= 1)):
        raise ValueError(f"expected normalized [left,top,right,bottom], got {value!r}")
    return value


def integer(value, lower):
    if type(value) != int or value < lower:
        raise ValueError(f"expected an integer >= {lower}, got {value!r}")
    return value


@dataclass
class Cue:
    index: int
    identifier: str
    start: int
    end: int
    line_index: int
    settings: str
    payload: list


def parse(source):
    lines = source.splitlines(keepends=True)
    if not lines or not re.fullmatch(r"WEBVTT(?:[ \t].*)?", lines[0].lstrip("\ufeff").rstrip("\r\n")):
        raise ValueError("missing WEBVTT header")
    content = []
    cues = []
    has_style = False
    for i in range(len(lines) + 1):
        if i < len(lines) and lines[i].rstrip("\r\n").strip(" \t"):
            content.append(i)
            continue
        if not content:
            continue
        block = [lines[j].rstrip("\r\n") for j in content]
        pos = 0 if "-->" in block[0] else 1
        if content[0] == 0:
            if any("-->" in line for line in block):
                raise ValueError("separate header from cues with a blank line")
        elif re.match(r"^NOTE(?:[ \t]|$)", block[0]):
            pass
        elif block[0] in ("STYLE", "REGION") and (len(block) < 2 or "-->" not in block[1]):
            has_style |= block[0] == "STYLE"
        else:
            match = TIMES.fullmatch(block[pos]) if len(block) > pos else None
            if not match:
                raise ValueError(f"invalid cue timing near line {content[0] + 1}")
            start, end = millis(match[1]), millis(match[3])
            if start >= end or (cues and start < cues[-1].start):
                raise ValueError(f"cue at line {content[0] + 1} needs positive duration and ordered starts")
            cues.append(Cue(len(cues) + 1, block[0] if pos else "", start, end, content[pos],
                            match[4] or "", block[pos + 1:]))
        content = []
    return lines, cues, has_style


def config(data, count):
    if not isinstance(data, dict) or set(data) - {"regions", "cue_overrides"} or not isinstance(data.get("regions"), list):
        raise ValueError("expected regions array and optional cue_overrides object")
    regions = []
    for item in data["regions"]:
        if not isinstance(item, dict) or set(item) != {"label", "start_ms", "end_ms", "rect"}:
            raise ValueError("each region requires label, start_ms, end_ms, rect")
        if not isinstance(item["label"], str) or not item["label"].strip():
            raise ValueError("region label must be nonempty")
        start, end = integer(item["start_ms"], 0), integer(item["end_ms"], 0)
        if start >= end:
            raise ValueError("region needs a positive time span")
        regions.append({**item, "rect": rectangle(item["rect"])})
    overrides = data.get("cue_overrides", {})
    if not isinstance(overrides, dict):
        raise ValueError("cue_overrides must be an object keyed by 1-based cue number")
    for key, item in overrides.items():
        if (not key.isascii() or not key.isdecimal() or str(int(key)) != key or not 1 <= int(key) <= count or
                not isinstance(item, dict) or set(item) - {"rows", "locked_rect"}):
            raise ValueError(f"invalid cue_overrides entry {key!r}")
        if "rows" in item:
            integer(item["rows"], 1)
        if "locked_rect" in item:
            rectangle(item["locked_rect"])
    return regions, overrides


def rows_for(payload, width):
    # Long words, whitespace, fonts and bidi affect actual wrapping. Authors can override rows.
    capacity = max(1, math.floor(32 * width))
    total = 0
    for line in payload:
        words = html.unescape(re.sub(r"<[^>]*>", "", line)).split()
        used, rows = 0, 1
        for word in words:
            units = sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1
                        for c in word if not unicodedata.combining(c))
            if used and used + 1 + units > capacity:
                rows += 1
                used = 0
            occupied = units + (used + 1 if used else 0)
            rows += max(0, occupied - 1) // capacity
            used = ((occupied - 1) % capacity + 1) if occupied else 0
        total += rows
    return max(1, total)


def predicted(x, y, width, rows):
    return [round(max(0, x - width / 2 - PAD), 6), round(max(0, y - PAD), 6),
            round(min(1, x + width / 2 + PAD), 6), round(y + ROW * rows + PAD, 6)]


def snapped(x, line, width, rows):
    # On the measured 360 px-high player one default line step is 21 px.
    # The bottom snap hugs the frame edge, moving upward as new rows wrap.
    if line == "-1":
        top, bottom = 1 - rows * ROW - PAD, 1
    else:
        top, bottom = .05, .065 + rows * ROW + PAD
    return [round(max(0, x - width / 2 - PAD), 6), round(top, 6),
            round(min(1, x + width / 2 + PAD), 6), round(bottom, 6)]


def generated_settings(pose):
    return f"line:{SNAP[pose]} position:50%,center size:100%"


def text_bounds(cue, width, override):
    limit = max(1, math.floor(32 * width))
    plain = html.unescape(re.sub(r"<[^>]*>", "", " ".join(cue.payload)))
    if any(sum(2 if unicodedata.east_asian_width(c) in ("W", "F") else 1
               for c in word if not unicodedata.combining(c)) > limit for word in plain.split()):
        return None, "long unbroken token requires a measured lock"
    return max(rows_for(cue.payload, width), override.get("rows", 1)), None


def options(cue, override, has_style):
    tokens = cue.settings.split()
    settings = dict(token.split(":", 1) for token in tokens if ":" in token)
    if has_style:
        return [], "track STYLE may change layout"
    if "locked_rect" in override:
        return [("locked", override["locked_rect"])], "editor-measured lock"
    if any(re.search(r"<(?:\d{2,}:)?\d{2}:\d{2}\.\d{3}>", line) for line in cue.payload):
        return [], "time-dependent cue text requires a measured lock covering its full interval"
    if any(re.search(r"<(?:ruby|rt)(?:[. >])", line, re.I) for line in cue.payload):
        return [], "ruby requires a measured lock"
    if len(settings) != len(tokens) or set(settings) - {"line", "position", "size", "align"}:
        return [], "unsupported or duplicate setting"
    if settings.get("align", "center") != "center":
        return [], "authored noncenter alignment requires a measured lock"
    if set(settings) & {"size", "line", "position"}:
        try:
            line = settings["line"].removesuffix(",start")
            x = pct(settings.get("position", "50%").removesuffix(",center"))
            y = None if settings["line"] in SNAP.values() else pct(line)
            width = pct(settings.get("size", "100%"))
        except (KeyError, ValueError):
            return [], "authored geometry requires a measured lock"
        if width == 0 or x - width / 2 < -1e-9 or x + width / 2 > 1 + 1e-9:
            return [], "authored box relies on player clamping"
        rows, reason = text_bounds(cue, width, override)
        if reason:
            return [], reason
        if y is None:
            return [("locked", snapped(x, line, width, rows))], "authored placement"
        if any(rows_for([s], width) > 1 for s in cue.payload):
            return [], "authored percentage line may clip wrapped text; supply a measured lock"
        return [("locked", predicted(x, y, width, rows))], "authored placement"
    rows, reason = text_bounds(cue, WIDTH, override)
    if reason:
        return [], reason
    return [(name, snapped(0.5, line, WIDTH, rows)) for name, line in SNAP.items()], "automatic"


def prepare(cue, regions, override, has_style, calibrated=None):
    placements, mode = options(cue, override, has_style)
    candidates = []
    for pose, layout in placements:
        observed = (calibrated or {}).get(pose)
        box = observed["padded_paint"] if observed and observed["complete"] else layout
        conflicts = []
        for region in regions:
            start, end = max(cue.start, region["start_ms"]), min(cue.end, region["end_ms"])
            if start < end and overlaps(box, region["rect"]):
                conflicts.append({"label": region["label"], "start_ms": start, "end_ms": end})
        candidates.append({"pose": pose, "rect": box, "layout_rect": layout, "conflicts": conflicts,
                           "outside": layout[1] < 0 or layout[3] > 1,
                           "native_complete": observed["complete"] if observed else None})
    return {"number": cue.index, "id": cue.identifier, "start_ms": cue.start, "end_ms": cue.end,
            "mode": mode, "candidates": candidates, "status": "review", "pose": None, "reason": None}


def episodes(cues):
    group, end = [], 0
    for cue in cues:
        if group and cue.start >= end:
            yield group
            group, end = [], 0
        group.append(cue)
        end = max(end, cue.end)
    if group:
        yield group


def solve(cues, decisions):
    # State retains only previous reading position and rectangles with a live interval.
    # Each trace is a persistent linked list, so advancing a long file is linear in cue count
    # for constant overlap, excluding the input region scan and output certificates.
    states = {((), None): (0, None)}
    for group in episodes(cues):
        previous = states
        failure = None
        for cue in group:
            decision = decisions[cue.index - 1]
            valid = [c for c in decision["candidates"] if not c["conflicts"] and not c["outside"]
                     and c["native_complete"] is not False]
            if not valid:
                failure = (f"cue {cue.index} has no individually admissible constant position" if decision["candidates"]
                           else f"cue {cue.index}: {decision['mode']}")
                break
            following = {}
            for (active, last), (cost, tail) in states.items():
                live = tuple((n, b) for n, b in active if cues[n - 1].end > cue.start)
                for candidate in valid:
                    box, pose = candidate["layout_rect"], candidate["pose"]
                    if any(overlaps(box, b) for n, b in live):
                        continue
                    band = "upper" if (box[1] + box[3]) / 2 < 0.5 else "lower"
                    score = cost + (pose == "upper") + 2 * (last is not None and band != last)
                    key = (live + ((cue.index, tuple(box)),), band)
                    if key not in following or score < following[key][0]:
                        following[key] = score, ((cue.index, pose), tail)
            if not following or len(following) > STATE_LIMIT:
                failure = ("overlapping cues have no joint admissible placement" if not following
                           else f"exact search exceeded {STATE_LIMIT} states")
                break
            states = following
        if failure:
            for cue in group:
                decisions[cue.index - 1]["reason"] = failure
            best = min(previous.values(), key=lambda item: item[0])
            states = {((), None): best}
        else:
            merged = {}
            for (_, band), result in states.items():
                if ((), band) not in merged or result[0] < merged[((), band)][0]:
                    merged[((), band)] = result
            states = merged
    cost, tail = min(states.values(), key=lambda item: item[0])
    while tail:
        (number, pose), tail = tail
        decisions[number - 1].update(pose=pose, status="locked" if pose == "locked" else "placed")
    return cost


def plan(source, data, native=None):
    lines, cues, has_style = parse(source)
    regions, overrides = config(data, len(cues))
    measurements = native["cues"] if native else {}
    decisions = [prepare(cue, regions, overrides.get(str(cue.index), {}), has_style,
                         measurements.get(str(cue.index))) for cue in cues]
    cost = solve(cues, decisions)
    live = []
    joint_conflicts = []
    for d in decisions:
        live = [p for p in live if p["end_ms"] > d["start_ms"]]
        if d["status"] == "review":
            for p in live:
                pairs = [[a["pose"], b["pose"]] for a in p["candidates"] for b in d["candidates"]
                         if overlaps(a["layout_rect"], b["layout_rect"])]
                if pairs:
                    joint_conflicts.append({"cue_numbers": [p["number"], d["number"]],
                                            "start_ms": d["start_ms"],
                                            "end_ms": min(p["end_ms"], d["end_ms"]), "pose_pairs": pairs})
            live.append(d)
    for cue, decision in zip(cues, decisions):
        if decision["status"] == "placed":
            line = lines[cue.line_index]
            clean = line.rstrip("\r\n")
            pose = decision["pose"]
            suffix = " " + generated_settings(pose)
            if "align:center" not in cue.settings.split():
                suffix += " align:center"
            lines[cue.line_index] = clean + suffix + line[len(clean):]
    report = {"schema": 2, "profile": "horizontal-640x360-snap", "coordinates": "normalized xyxy",
              "native_renderer": native["renderer"] if native else None,
              "intervals": "start inclusive, end exclusive", "cost": cost, "regions": regions,
              "review_count": sum(d["status"] == "review" for d in decisions),
              "joint_conflicts": joint_conflicts, "cues": decisions}
    return "".join(lines), report


def preview(report):
    rows = ["  #       time (ms)   result    position  cue"]
    for d in report["cues"]:
        rows.append(f"{d['number']:3}  {d['start_ms']:6}–{d['end_ms']:<6}   {d['status']:<8}  "
                    f"{(d['pose'] or '—'):<8}  {d['id'] or '(unlabelled)'}")
        if d["reason"]:
            rows.append("     " + d["reason"])
        for candidate in d["candidates"]:
            if candidate["native_complete"] is False:
                rows.append(f"     {candidate['pose']}: pixels differ from the complete wrapping reference")
            if candidate["outside"]:
                rows.append(f"     {candidate['pose']}: layout may extend outside the frame")
            for obstacle in candidate["conflicts"]:
                rows.append(f"     {candidate['pose']}: {obstacle['label']} "
                            f"{obstacle['start_ms']}–{obstacle['end_ms']} ms")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vtt", type=Path, help="UTF-8 WebVTT input")
    parser.add_argument("track", type=Path, help="JSON with normalized rectangles in millisecond intervals")
    parser.add_argument("--out", required=True, type=Path, help="new or empty output directory")
    parser.add_argument("--fail-on-review", action="store_true", help="return 3 after writing review items")
    parser.add_argument("--native", action="store_true",
                        help="measure painted cue bounds in local Chromium at 640×360 (requires render dependencies)")
    args = parser.parse_args()
    try:
        source, data = args.vtt.read_bytes().decode(), json.loads(args.track.read_text())
        native = None
        if args.native:
            from tools.native_profile import calibrate
            native = calibrate(source, data)
        result, report = plan(source, data, native)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent, prefix=".cc-") as tmp:
            work = Path(tmp) / "result"
            work.mkdir()
            (work / "captions.vtt").write_bytes(result.encode())
            (work / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
            (work / "preview.txt").write_text(preview(report))
            if native:
                (work / "native-profile.json").write_text(json.dumps(native, indent=2) + "\n")
            os.rename(work, args.out)
        print(preview(report), end="")
        return 3 if args.fail_on_review and report["review_count"] else 0
    except (OSError, ValueError, ImportError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"caption-clearance: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
