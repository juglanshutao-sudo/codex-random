"""Check local storyboard WebVTT tracks against their atlas files."""
import argparse
from dataclasses import asdict, dataclass
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

from PIL import Image

STAMP = re.compile(r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})", re.ASCII)
TIMING = re.compile(r"(\S+)[ \t]+-->[ \t]+(\S+)(?:[ \t]+.*)?")
CROP = re.compile(r"(?:pixel:)?([0-9]+),([0-9]+),([0-9]+),([0-9]+)")


class Finding(Exception):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


@dataclass
class Cue:
    line: int
    start_ms: int
    end_ms: int
    reference: str | None
    asset: str | None = None
    size: tuple | None = None
    crop: tuple | None = None
    verified: bool = False


def stamp(value):
    m = STAMP.fullmatch(value)
    if not m:
        raise ValueError("expected [HH:]MM:SS.mmm")
    h, minutes, s, ms = (int(n or 0) for n in m.groups())
    return ((h * 60 + minutes) * 60 + s) * 1000 + ms


def clock(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{ms:03}"


def blocks(lines):
    block = []
    for n, line in enumerate(lines, 1):
        if line.strip(" \t"):
            block.append((n, line))
        elif block:
            yield block
            block = []
    if block:
        yield block


def parse_track(track, report):
    lines = track.read_text(encoding="utf-8-sig").split("\n")
    if not lines or not re.fullmatch(r"WEBVTT(?:[ \t]+.*)?", lines[0]) or "-->" in lines[0]:
        report("header", 1, "expected WEBVTT signature")
        return []
    sections = iter(blocks(lines))
    header = next(sections)
    for n, line in header[1:]:
        if "-->" in line:
            report("header", n, "blank line required between header and first cue")
        if line.startswith("X-TIMESTAMP-MAP"):
            report("time-map", n, "timeline uses local VTT time; MPEGTS mapping unavailable")
    cues = []
    for block in sections:
        n, first = block[0]
        if re.match(r"^NOTE(?:[ \t]|$)", first) or first in ("STYLE", "REGION"):
            continue
        timing_index = 0 if "-->" in first else 1
        if timing_index >= len(block):
            report("timing", n, "cue has no timestamp line")
            continue
        n, raw = block[timing_index]
        match = TIMING.fullmatch(raw)
        try:
            if not match:
                raise ValueError("expected start --> end")
            start, end = map(stamp, match.groups())
            if end <= start:
                raise ValueError("end must be after start")
        except ValueError as err:
            report("timing", n, str(err))
            continue
        if cues and start < cues[-1].start_ms:
            report("order", n, "start precedes the previous cue's start")
        payload = block[timing_index+1:]
        ref = None
        if len(payload) == 1:
            ref = payload[0][1].strip(" \t")
        else:
            report("payload", n, "expected exactly one image URL on the next line")
        cues.append(Cue(n, start, end, ref))
    if not cues:
        report("empty", 1, "no timed thumbnail cues")
    return cues


def location(ref, track, root, site_root):
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in ref):
        raise Finding("path", "control character in reference")
    try:
        url = urlsplit(ref)
    except ValueError as err:
        raise Finding("path", str(err)) from err
    if url.scheme or url.netloc or ref.startswith("//"):
        raise Finding("external", "only local references can be checked")
    if not url.path or re.search(r"%(?![0-9a-fA-F]{2})", url.path):
        raise Finding("path", "empty path or malformed percent escape")
    try:
        name = unquote(url.path, errors="strict")
        if "\\" in name or any(ord(ch) < 32 or ord(ch) == 127 for ch in name):
            raise ValueError("backslash or control character in decoded path")
        if name.startswith("/"):
            if not site_root:
                raise Finding("path", "site-absolute URL requires --root")
            path = root / name.lstrip("/")
        else:
            path = track.parent / name
        path = path.resolve()
    except (ValueError, OSError, RuntimeError) as err:
        raise Finding("path", str(err)) from err
    if not path.is_relative_to(root):
        raise Finding("outside-root", "reference resolves outside the asset root")
    return path, url.fragment


def dimensions(path, cache):
    if path not in cache:
        if not path.is_file():
            cache[path] = Finding("missing", "asset is absent or is not a regular file")
        else:
            try:
                with Image.open(path, formats=["JPEG", "PNG", "WEBP", "GIF"]) as im:
                    cache[path] = im.size
            except (OSError, ValueError, Image.DecompressionBombError) as err:
                cache[path] = Finding("image", f"unreadable image header ({type(err).__name__})")
    item = cache[path]
    if isinstance(item, Finding):
        raise item
    return item


def crop_value(fragment):
    # A storyboard cue describes exactly one rectangle. Split literal delimiters
    # before decoding; %3D and %26 inside a component remain data.
    pairs = fragment.split("&")
    if len(pairs) != 1:
        raise Finding("fragment", "expected one xywh component per storyboard cue")
    name, equals, value = pairs[0].partition("=")
    if not equals or re.search(r"%(?![0-9A-Fa-f]{2})", fragment):
        raise Finding("fragment", "missing literal '=' separator or malformed percent escape")
    try:
        name, value = (unquote(part, errors="strict") for part in (name, value))
    except UnicodeDecodeError as err:
        raise Finding("fragment", "fragment is not valid UTF-8") from err
    if name != "xywh":
        raise Finding("fragment", "expected one xywh component per storyboard cue")
    return value


def verify(cue, track, root, site_root, cache):
    path, fragment = location(cue.reference, track, root, site_root)
    cue.asset = path.relative_to(root).as_posix()
    cue.size = dimensions(path, cache)
    w, h = cue.size
    if fragment:
        match = CROP.fullmatch(crop_value(fragment))
        if not match:
            raise Finding("fragment", "expected xywh=[pixel:]x,y,width,height in integer pixels")
        try:
            x, y, tw, th = map(int, match.groups())
        except ValueError as err:
            raise Finding("fragment", "rectangle integer is too long") from err
    else:
        x, y, tw, th = 0, 0, w, h
    cue.crop = (x, y, tw, th)
    if tw <= 0 or th <= 0:
        raise Finding("crop-empty", "crop width and height must be positive")
    if x + tw > w or y + th > h:
        raise Finding("crop-bounds", f"crop ({x},{y},{tw},{th}) exceeds physical {w}x{h}")
    cue.verified = True


def timeline(cues, start, end, report):
    # The cue with the furthest end covers every new start until that end.
    frontier = start
    previous = None
    for cue in sorted(cues, key=lambda c: (c.start_ms, c.line)):
        left, right = max(start, cue.start_ms), min(end, cue.end_ms)
        if right <= left:
            continue
        if left > frontier:
            report("gap", cue.line, "no cue scheduled", frontier, left)
        elif left < frontier:
            report("overlap", cue.line, f"also covered by line {previous}", left, min(frontier, right))
        if right > frontier:
            frontier, previous = right, cue.line
    if frontier < end:
        report("gap", None, "no cue scheduled", frontier, end)


def audit(path, root=None, start=0, end=None):
    track = path.absolute()
    base = (root or track.parent).resolve()
    if not base.is_dir():
        raise ValueError("asset root must be an existing directory")
    if start < 0 or (end is not None and end <= start):
        raise ValueError("audit end must be after its nonnegative start")
    issues = []

    def report(code, line, message, begin=None, finish=None):
        item = dict(code=code, line=line, message=message)
        if begin is not None:
            item.update(start_ms=begin, end_ms=finish)
        issues.append(item)

    cues = parse_track(track, report)
    cache = {}
    for cue in cues:
        if cue.reference is not None:
            try:
                verify(cue, track, base, root is not None, cache)
            except Finding as err:
                report(err.code, cue.line, f"{cue.reference!r}: {err}", cue.start_ms, cue.end_ms)
    window_end = end if end is not None else max([start] + [c.end_ms for c in cues])
    timeline(cues, start, window_end, report)
    return dict(track=str(path), window_ms=[start, window_end], end_supplied=end is not None,
                cues=[asdict(c) for c in cues], issues=issues)


def preview(result, base, position):
    """Decode the image and return the exact pixels visible in the cue at position."""
    begin, end = result["window_ms"]
    if not begin <= position < end:
        raise Finding("outside-window", f"{clock(position)} is outside the audit window")
    active = [c for c in result["cues"] if c["start_ms"] <= position < c["end_ms"]]
    if not active:
        raise Finding("gap", f"no thumbnail at {clock(position)}")
    if len(active) > 1:
        lines = ", ".join(str(c["line"]) for c in active)
        raise Finding("overlap", f"multiple thumbnails at {clock(position)} on lines {lines}")
    cue = active[0]
    if not cue["verified"]:
        raise Finding("unverified", f"line {cue['line']}: {cue['reference']!r} failed the audit")
    path = (base / cue["asset"]).resolve()
    if not path.is_relative_to(base):
        raise Finding("outside-root", "asset now resolves outside the release root")
    try:
        with Image.open(path, formats=["JPEG", "PNG", "WEBP", "GIF"]) as im:
            if tuple(cue["size"]) != im.size:
                raise Finding("image", "asset dimensions changed during audit")
            x, y, w, h = cue["crop"]
            tile = im.crop((x, y, x + w, y + h)).convert("RGBA")
            data = BytesIO()
            tile.save(data, format="PNG")
            return data.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as err:
        raise Finding("image", f"cannot decode {cue['asset']}: {err}") from err


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", type=Path)
    parser.add_argument("--root", type=Path, help="local release root, also maps / URLs")
    parser.add_argument("--start", type=stamp, default=0, help="first required time, [HH:]MM:SS.mmm")
    parser.add_argument("--end", type=stamp, help="exclusive required end, [HH:]MM:SS.mmm")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--format", choices=["text", "json"], default="text")
    output.add_argument("--preview-at", type=stamp, help="write the thumbnail at [HH:]MM:SS.mmm to stdout as PNG")
    args = parser.parse_args()
    try:
        result = audit(args.track, args.root, args.start, args.end)
    except (OSError, ValueError, RuntimeError) as err:
        print(f"atlas audit: {err}", file=sys.stderr)
        return 2
    if args.preview_at is not None:
        try:
            base = (args.root or args.track.absolute().parent).resolve()
            sys.stdout.buffer.write(preview(result, base, args.preview_at))
        except Finding as err:
            print(f"{err.code}: {err}", file=sys.stderr)
            return 1
        except (OSError, RuntimeError) as err:
            print(f"atlas audit: {err}", file=sys.stderr)
            return 2
        return 0
    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        cues, issues = result["cues"], result["issues"]
        print(f"{args.track}: {sum(c['verified'] for c in cues)}/{len(cues)} image references verified")
        begin, finish = result["window_ms"]
        end_label = "specified end" if result["end_supplied"] else "last cue end"
        print(f"Timeline [{clock(begin)}, {clock(finish)}) ({end_label}); {len(issues)} issue(s)")
        for item in issues:
            line = item["line"]
            span = (f" [{clock(item['start_ms'])}, {clock(item['end_ms'])})"
                    if "start_ms" in item else "")
            print(f"  {item['code']} @ {line if line is not None else 'EOF'}{span}  {item['message']}")
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    sys.exit(main())
