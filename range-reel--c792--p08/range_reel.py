#!/usr/bin/env python3
"""Plan byte coverage and materialize an offline, clear HLS media playlist."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, replace
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit


class ReelError(ValueError):
    """Invalid playlist or unusable offline input."""


LIMIT = (1 << 64) - 1


def uint(value, name):
    if not re.fullmatch(r"[0-9]{1,20}", value) or int(value) > LIMIT:
        raise ReelError(f"invalid {name}: {value!r}")
    return int(value)


def resource(uri):
    if uri != uri.strip() or any(ord(ch) < 32 for ch in uri):
        raise ReelError(f"invalid URI whitespace: {uri!r}")
    parsed = urlsplit(uri)
    if (not uri or parsed.scheme or parsed.netloc or parsed.query or parsed.fragment
            or uri.startswith("/") or "?" in uri or "#" in uri):
        raise ReelError(f"expected a relative local URI without query or fragment: {uri!r}")
    if re.search(r"%(?![0-9a-fA-F]{2})", uri):
        raise ReelError(f"invalid percent escape: {uri!r}")
    path = unquote(parsed.path, errors="strict")
    if "\\" in path or any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
        raise ReelError(f"invalid local filename: {uri!r}")
    path = posixpath.normpath(path)
    if path in (".", "..") or path.startswith(("../", "/")):
        raise ReelError(f"resource outside playlist directory: {uri!r}")
    return path


def attributes(value):
    result = {}
    attribute = re.compile(r'([A-Z0-9-]+)=("[^"]*"|[^,",]+)(,|$)')
    pos = 0
    while pos < len(value):
        match = attribute.match(value, pos)
        if not match or match[1] in result or (match[3] and match.end() == len(value)):
            raise ReelError(f"invalid attribute list: {value!r}")
        result[match[1]] = match[2]
        pos = match.end()
    return result


def quoted(attrs, key):
    value = attrs.get(key, "")
    if len(value) < 2 or not value.startswith('"') or not value.endswith('"'):
        raise ReelError(f"expected quoted {key} attribute")
    return value[1:-1]


@dataclass(frozen=True)
class Span:
    path: str
    start: int = 0
    stop: int | None = None

    def record(self):
        return {"resource": self.path, "start": self.start, "stop": self.stop}


def resolve(path, spec, previous=None):
    if spec is None:
        return Span(path)
    size, sep, raw = spec.partition("@")
    length = uint(size, "byte length")
    if length == 0:
        raise ReelError("byte length must be positive")
    if sep:
        start = uint(raw, "byte offset")
    elif previous and previous.path == path and previous.stop is not None:
        start = previous.stop
    else:
        raise ReelError("implicit offset requires the previous media segment to range the same resource")
    if start + length - 1 > LIMIT:
        raise ReelError("byte range exceeds 64-bit address space")
    return Span(path, start, start + length)


@dataclass(frozen=True)
class Segment:
    number: int
    period: int
    duration: str
    title: str
    span: Span
    init: Span | None


@dataclass
class Playlist:
    target: int
    version: int
    sequence: int
    period: int
    segments: list[Segment]
    independent: bool = False


def parse(text):
    lines = text.splitlines()
    if not lines or lines[0] != "#EXTM3U":
        raise ReelError("line 1: expected #EXTM3U")
    segments = []
    seq = period = 0
    target = None
    version = 1
    current_period = 0
    seen = set()
    pending_inf = pending_range = init = None
    ended = False
    previous = None
    required_version = 1
    header_tags = {"#EXT-X-VERSION", "#EXT-X-TARGETDURATION", "#EXT-X-MEDIA-SEQUENCE",
                   "#EXT-X-DISCONTINUITY-SEQUENCE", "#EXT-X-PLAYLIST-TYPE"}
    for line_no, line in enumerate(lines[1:], 2):
        if not line or (line.startswith("#") and not line.startswith("#EXT")):
            continue
        tag, colon, value = line.partition(":")
        try:
            if tag in header_tags:
                if tag in seen or not colon:
                    raise ReelError(f"duplicate or incomplete {tag}")
                if tag in {"#EXT-X-MEDIA-SEQUENCE", "#EXT-X-DISCONTINUITY-SEQUENCE"} and segments:
                    raise ReelError(f"late {tag}")
                seen.add(tag)
                if tag == "#EXT-X-PLAYLIST-TYPE":
                    if value != "VOD":
                        raise ReelError("only VOD media playlists are supported")
                elif tag == "#EXT-X-VERSION":
                    version = uint(value, "version")
                elif tag == "#EXT-X-TARGETDURATION":
                    target = uint(value, "target duration")
                    if target == 0:
                        raise ReelError("target duration must be positive")
                elif tag == "#EXT-X-MEDIA-SEQUENCE":
                    seq = uint(value, "media sequence")
                else:
                    if "#EXT-X-DISCONTINUITY" in seen:
                        raise ReelError("late discontinuity sequence")
                    period = current_period = uint(value, "discontinuity sequence")
            elif tag == "#EXT-X-MAP":
                attrs = attributes(value)
                spec = quoted(attrs, "BYTERANGE") if "BYTERANGE" in attrs else None
                if spec is not None and "@" not in spec:
                    raise ReelError("MAP BYTERANGE requires an explicit offset")
                init = resolve(resource(quoted(attrs, "URI")), spec)
                required_version = max(required_version, 6)
            elif tag == "#EXT-X-BYTERANGE":
                if pending_range is not None:
                    raise ReelError("duplicate BYTERANGE for one segment")
                pending_range = value
                required_version = max(required_version, 4)
            elif tag == "#EXTINF":
                duration, comma, title = value.partition(",")
                if (pending_inf or not comma or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", duration)
                        or Decimal(duration) <= 0):
                    raise ReelError("invalid or repeated EXTINF")
                pending_inf = (duration, title)
                if "." in duration:
                    required_version = max(required_version, 3)
            elif line == "#EXT-X-DISCONTINUITY":
                current_period += 1
                seen.add(tag)
            elif line == "#EXT-X-ENDLIST":
                if ended:
                    raise ReelError("duplicate ENDLIST")
                ended = True
            elif line == "#EXT-X-INDEPENDENT-SEGMENTS":
                seen.add(tag)
            elif tag == "#EXT-X-KEY" and attributes(value) == {"METHOD": "NONE"}:
                pass
            elif line.startswith("#"):
                raise ReelError(f"unsupported tag {tag}")
            else:
                if not pending_inf:
                    raise ReelError("expected EXTINF before segment URI")
                media = resolve(resource(line), pending_range, previous)
                number = seq + len(segments)
                if max(number, current_period) > LIMIT:
                    raise ReelError("sequence number exceeds 64-bit range")
                segments.append(Segment(number, current_period, *pending_inf, media, init))
                previous, pending_range, pending_inf = media, None, None
        except (ValueError, UnicodeError) as exc:
            raise ReelError(f"line {line_no}: {exc}") from exc
    if pending_inf or pending_range is not None:
        raise ReelError("missing segment URI at end of playlist")
    if not ended or not segments or target is None:
        raise ReelError("expected a finished media playlist with TARGETDURATION, segments and ENDLIST")
    if version < required_version:
        raise ReelError(f"tags require playlist version {required_version} or higher")
    for seg in segments:
        if Decimal(seg.duration).to_integral_value(rounding=ROUND_HALF_UP) > target:
            raise ReelError(f"segment {seg.number}: rounded EXTINF exceeds TARGETDURATION")
    return Playlist(target, version, seq, period, segments, "#EXT-X-INDEPENDENT-SEGMENTS" in seen)


def select_window(playlist, selector):
    """Resolve the complete playlist first so the cut inherits byte offsets and its active map."""
    if selector is None:
        return playlist
    first_text, sep, last_text = selector.partition(":")
    first = uint(first_text, "first sequence")
    last = uint(last_text, "last sequence") if sep else first
    low = playlist.segments[0].number
    high = playlist.segments[-1].number
    if not low <= first <= last <= high:
        raise ReelError(f"sequence window {selector!r} must be inside {low}:{high}, in playback order")
    segments = playlist.segments[first - low:last - low + 1]
    return replace(playlist, sequence=first, period=segments[0].period, segments=segments)


def coverage(spans):
    by_path = defaultdict(set)
    for span in spans:
        by_path[span.path].add((span.start, span.stop))
    result = []
    for path, intervals in sorted(by_path.items()):
        if (0, None) in intervals:
            result.append(Span(path))
            continue
        merged = []
        for start, stop in sorted(intervals):
            if merged and start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], stop)
            else:
                merged.append([start, stop])
        result.extend(Span(path, start, stop) for start, stop in merged)
    return result


def plan(playlist):
    maps = {}
    rows = []
    spans = []
    for seg in playlist.segments:
        if seg.init is not None:
            maps.setdefault(seg.init, f"init-{len(maps):04d}")
        rows.append({"sequence": seg.number, "discontinuity_sequence": seg.period,
                     "duration": seg.duration, "title": seg.title, **seg.span.record(),
                     "map": maps.get(seg.init)})
        spans.append(seg.span)
    physical = coverage([*maps, *spans])
    size = None if any(s.stop is None for s in physical) else sum(s.stop - s.start for s in physical)
    return {"schema": 1, "interval": "[start,stop)", "unique_bytes": size,
            "maps": [{"id": ident, **span.record()} for span, ident in maps.items()],
            "segments": rows, "physical": [span.record() for span in physical]}


def regular_file(root, name):
    source = (root / name).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        raise ReelError(f"missing or nonlocal regular file: {name}")
    return source


def fingerprint(root, span, sink=None):
    """Hash the exact bytes in a span, optionally writing the same bytes to a sink."""
    source = regular_file(root, span.path)
    digest = hashlib.sha256()
    with source.open("rb") as src:
        size = os.fstat(src.fileno()).st_size
        stop = size if span.stop is None else span.stop
        if stop > size:
            raise ReelError(f"{span.path}: requested [{span.start},{stop}) exceeds {size} bytes")
        src.seek(span.start)
        remaining = stop - span.start
        while remaining:
            block = src.read(min(remaining, 1024 * 1024))
            if not block:
                raise ReelError(f"{span.path}: short read")
            digest.update(block)
            if sink is not None:
                sink.write(block)
            remaining -= len(block)
    return {"bytes": stop - span.start, "sha256": digest.hexdigest()}


def layout(playlist):
    """Return the normalized playback manifest and ordered (filename, source span) work list."""
    lines = ["#EXTM3U", f"#EXT-X-VERSION:{playlist.version}",
             f"#EXT-X-TARGETDURATION:{playlist.target}", "#EXT-X-PLAYLIST-TYPE:VOD",
             f"#EXT-X-MEDIA-SEQUENCE:{playlist.sequence}",
             f"#EXT-X-DISCONTINUITY-SEQUENCE:{playlist.period}"]
    if playlist.independent:
        lines.append("#EXT-X-INDEPENDENT-SEGMENTS")
    mapped = {}
    files = []
    period = playlist.period
    last_map = None
    for seg in playlist.segments:
        lines.extend(["#EXT-X-DISCONTINUITY"] * (seg.period - period))
        period = seg.period
        if seg.init and seg.init != last_map:
            if seg.init not in mapped:
                name = f"init-{len(mapped):04d}.mp4"
                files.append((name, seg.init))
                mapped[seg.init] = name
            lines.append(f'#EXT-X-MAP:URI="{mapped[seg.init]}"')
        last_map = seg.init
        suffix = Path(seg.span.path).suffix.lower()
        if seg.init and suffix in (".mp4", ".m4v", ".m4a"):
            suffix = ".m4s"
        elif not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
            suffix = ".bin"
        name = f"seg-{seg.number:06d}{suffix}"
        files.append((name, seg.span))
        lines.extend([f"#EXTINF:{seg.duration},{seg.title}", name])
    lines.append("#EXT-X-ENDLIST")
    return "\n".join(lines) + "\n", files


def extract(playlist, root, output):
    """Publish a complete directory. Fail if the destination is already present."""
    root = root.resolve()
    if output.exists() or output.is_symlink():
        raise ReelError(f"output already exists: {output}")
    result = plan(playlist)
    manifest, files = layout(playlist)
    receipts = []
    with TemporaryDirectory(dir=output.parent, prefix=".range-reel-") as scratch:
        stage = Path(scratch) / "package"
        stage.mkdir()
        for name, span in files:
            with (stage / name).open("xb") as sink:
                receipts.append({"file": name, **fingerprint(root, span, sink)})
        (stage / "index.m3u8").write_text(manifest, encoding="utf-8")
        result["files"] = receipts
        (stage / "plan.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        # Exclusive reservation prevents overwriting an existing or concurrently published directory.
        output.mkdir()
        try:
            stage.replace(output)
        except OSError:
            output.rmdir()
            raise
    return result


def verify(playlist, root, output):
    """Re-derive filenames, expected manifest, source bytes and ledger from the input package."""
    output = output.resolve()
    root = root.resolve()
    manifest, files = layout(playlist)
    index = regular_file(output, "index.m3u8")
    if index.read_bytes() != manifest.encode("utf-8"):
        raise ReelError("index.m3u8 differs from expected playback order or metadata")
    ledger = plan(playlist)
    receipts = []
    for name, span in files:
        expected = fingerprint(root, span)
        actual = fingerprint(output, Span(name))
        if actual != expected:
            raise ReelError(f"{name} differs from source {span.path} at [{span.start},{span.stop})")
        receipts.append({"file": name, **actual})
    ledger["files"] = receipts
    if json.loads(regular_file(output, "plan.json").read_text(encoding="utf-8")) != ledger:
        raise ReelError("plan.json differs from the re-derived source ledger")
    return len(receipts)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for action, help_text in [("plan", "print logical segments and unique physical ranges as JSON"),
                              ("extract", "write standalone slices, playlist and SHA-256 ledger"),
                              ("verify", "compare packaged bytes, manifest and ledger against the original sources")]:
        command = sub.add_parser(action, help=help_text)
        command.add_argument("playlist", type=Path)
        command.add_argument("--sequence", metavar="FIRST[:LAST]", help="absolute HLS media sequence or inclusive window")
        if action != "plan":
            command.add_argument("output", type=Path, help="package directory (must be new for extract)")
    args = parser.parse_args(argv)
    try:
        playlist = parse(args.playlist.read_text(encoding="utf-8"))
        playlist = select_window(playlist, args.sequence)
        if args.command == "plan":
            print(json.dumps(plan(playlist), indent=2))
        elif args.command == "verify":
            count = verify(playlist, args.playlist.resolve().parent, args.output)
            print(f"Verified {count} files, index.m3u8 and plan.json against source bytes")
        else:
            result = extract(playlist, args.playlist.resolve().parent, args.output)
            print(f"{len(result['segments'])} segments, {len(result['maps'])} maps -> {args.output / 'index.m3u8'}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"range-reel: {exc}\n")


if __name__ == "__main__":
    main()
