#!/usr/bin/env python3
"""Reconstruct a local HLS WebVTT rendition and its 90 kHz provenance ledger."""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

PERIOD = 1 << 33
STAMP = r"(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
TIMING = re.compile(rf"({STAMP})[ \t]+-->[ \t]+({STAMP})([ \t]+.*)?")


class InputError(ValueError):
    """An input outside the supported profile."""


def ms(stamp):
    if not re.fullmatch(STAMP, stamp):
        raise InputError(f"invalid WebVTT timestamp {stamp!r}")
    total = 0
    for field in stamp[:-4].split(":"):
        total = total * 60 + int(field)
    return total * 1000 + int(stamp[-3:])


def stamp(ticks):
    seconds, fraction = divmod((ticks + 45) // 90, 1000)
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}.{fraction:03}"


def unwrap(raw, previous):
    if not 0 <= raw < PERIOD:
        raise InputError("MPEGTS must fit in 33 bits")
    if previous is None:
        return raw
    delta = (raw - previous) % PERIOD
    if delta == PERIOD // 2:
        raise InputError("ambiguous half-period clock step")
    if delta > PERIOD // 2:
        delta -= PERIOD
    return previous + delta


@dataclass(frozen=True)
class Segment:
    sequence: int
    uri: str
    path: Path
    duration: Fraction


def local_path(base, uri):
    parts = urlsplit(uri)
    name = unquote(parts.path, errors="strict")
    if parts.scheme or parts.netloc or parts.query or parts.fragment or not name or Path(name).is_absolute():
        raise InputError(f"expected a relative local URI, got {uri!r}")
    result = (base / name).resolve()
    if not result.is_relative_to(base) or not result.is_file():
        raise InputError(f"missing segment or outside playlist directory: {uri!r}")
    return result


def read_playlist(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "#EXTM3U":
        raise InputError("expected #EXTM3U on first line")
    sequence, segments, duration = 0, [], None
    ended = False
    target = None
    for number, line in enumerate(lines[1:], 2):
        if not line or (line.startswith("#") and not line.startswith("#EXT")):
            continue
        if ended:
            raise InputError(f"line {number}: content after ENDLIST")
        if line == "#EXT-X-ENDLIST":
            ended = True
        elif re.fullmatch(r"#EXT-X-TARGETDURATION:[1-9][0-9]*", line):
            target = int(line.partition(":")[2])
        elif re.fullmatch(r"#EXT-X-MEDIA-SEQUENCE:[0-9]+", line) and not segments:
            sequence = int(line.partition(":")[2])
        elif line == "#EXT-X-PLAYLIST-TYPE:VOD" or re.fullmatch(r"#EXT-X-VERSION:[1-9][0-9]*", line):
            continue
        elif line.startswith("#EXTINF:") and duration is None:
            match = re.fullmatch(r"#EXTINF:([0-9]+(?:\.[0-9]+)?),.*", line)
            if not match or Fraction(match[1]) <= 0:
                raise InputError(f"line {number}: invalid EXTINF")
            duration = Fraction(match[1])
        elif line.startswith("#EXT"):
            raise InputError(f"line {number}: unsupported or misplaced {line.split(':')[0]}")
        elif duration is None:
            raise InputError(f"line {number}: segment missing EXTINF")
        else:
            segments.append(Segment(sequence + len(segments), line, local_path(path.resolve().parent, line), duration))
            duration = None
    if not ended or duration is not None or not segments or target is None:
        raise InputError("expected a complete, nonempty media playlist with TARGETDURATION and ENDLIST")
    if any(int(seg.duration + Fraction(1, 2)) > target for seg in segments):
        raise InputError("EXTINF exceeds TARGETDURATION after rounding")
    return segments


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    identifier: str | None
    settings: str
    payload: str


def settings_key(settings):
    """WebVTT cue settings are unordered, each setting name may occur once."""
    pairs = {}
    for token in settings.split():
        key, colon, value = token.partition(":")
        if not colon or not value or key in pairs:
            raise InputError(f"malformed or repeated cue setting: {token!r}")
        pairs[key] = value
    return tuple(sorted(pairs.items()))


def parse_fragment(data):
    blocks = re.split(r"\n{2,}", data.rstrip("\n"))
    header = blocks[0].split("\n")
    if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", header[0]) or "-->" in header[0]:
        raise InputError("expected WEBVTT header")
    mapping = None
    for line in header[1:]:
        if not line.startswith("X-TIMESTAMP-MAP=") or mapping is not None:
            raise InputError(f"unexpected header field {line!r}")
        fields = line.partition("=")[2].split(",")
        pairs = dict(field.partition(":")[::2] for field in fields)
        if len(fields) != 2 or pairs.keys() != {"LOCAL", "MPEGTS"} or not re.fullmatch(r"[0-9]+", pairs["MPEGTS"]):
            raise InputError("malformed X-TIMESTAMP-MAP")
        mapping = (ms(pairs["LOCAL"]), int(pairs["MPEGTS"]))
    cues = []
    for block in blocks[1:]:
        lines = block.split("\n")
        if re.fullmatch(r"NOTE(?:[ \t].*)?", lines[0]):
            continue
        pos = 0 if "-->" in lines[0] else 1
        timing = TIMING.fullmatch(lines[pos]) if pos < len(lines) else None
        if not timing:
            raise InputError(f"unsupported block or invalid cue timing: {lines[0]!r}")
        start, end = ms(timing[1]), ms(timing[2])
        payload = "\n".join(lines[pos + 1:])
        if start >= end:
            raise InputError("invalid interval")
        cues.append(Cue(start, end, lines[0] if pos else None, timing[3] or "", payload))
    return mapping, cues


def map_inline(cue, offset):
    """Presentation timestamps embedded in cue text share the cue's local clock."""
    previous = cue.start
    def shift(match):
        nonlocal previous
        moment = ms(match.group(1))
        if not previous < moment < cue.end:
            raise InputError("inline timestamps must advance strictly within their cue")
        previous = moment
        return "<" + stamp(offset + moment * 90) + ">"
    return re.sub(r"<([0-9][^<>]*)>", shift, cue.payload)


def render(cues):
    blocks = []
    for cue in cues:
        label = "" if cue.identifier is None else cue.identifier + "\n"
        blocks.append(label + stamp(cue.start) + " --> " + stamp(cue.end) + cue.settings + "\n" + cue.payload)
    return "WEBVTT\n\n" + "\n\n".join(blocks) + ("\n" if blocks else "")


def reconstruct(path, origin_pts=None):
    segments = read_playlist(path)
    output, sources, clocks = [], [], []
    origin, previous = origin_pts, None
    prior = {}
    elapsed = Fraction(0)
    last_cue_reference = None
    for seg in segments:
        try:
            mapping, cues = parse_fragment(seg.path.read_text(encoding="utf-8-sig"))
            local, raw = mapping or (0, 0)
            if not 0 <= raw < PERIOD:
                raise InputError("MPEGTS must fit in 33 bits")
            # LOCAL may be far outside this segment. Compare maps at the same
            # local coordinate before choosing a 33-bit epoch.
            intercept = raw - local * 90
            if cues and last_cue_reference is not None:
                # A muxer can relabel LOCAL and every cue without changing
                # presentation time. Anchor at content instead of a label.
                cue_clock = min(cue.start for cue in cues) * 90
                last_start, last_time = last_cue_reference
                expected = last_time + round((elapsed - last_start) * 90000)
                intercept = unwrap((intercept + cue_clock) % PERIOD, expected) - cue_clock
            elif previous is not None:
                intercept = unwrap(intercept % PERIOD, previous)
            if cues:
                last_cue_reference = (elapsed, intercept + min(cue.start for cue in cues) * 90)
            previous = intercept
            tick = intercept + local * 90
            if origin is None:
                origin = tick
            elif seg == segments[0]:
                origin = unwrap(origin, tick)
            offset = tick - local * 90 - origin
            clocks.append(dict(sequence=seg.sequence, uri=seg.uri, extinf_s=str(seg.duration),
                               source="header" if mapping else "RFC-zero", local_ms=local, raw_pts=raw,
                               unwrapped_pts=tick, epoch=tick // PERIOD, input_cues=len(cues)))
            current = defaultdict(deque)
            for number, cue in enumerate(cues, 1):
                mapped = Cue(offset + cue.start * 90, offset + cue.end * 90, cue.identifier, cue.settings, map_inline(cue, offset))
                if mapped.start < 0:
                    raise InputError(f"cue {number} precedes output zero; supply an earlier --origin-pts")
                key = (mapped.start, mapped.end, mapped.identifier,
                       settings_key(mapped.settings), mapped.payload)
                if prior.get(key):
                    index = prior[key].popleft()
                    action = "adjacent-copy"
                else:
                    index = len(output)
                    output.append(mapped)
                    sources.append([])
                    action = "kept"
                sources[index].append(dict(sequence=seg.sequence, cue=number, action=action,
                                           local_start_ms=cue.start, local_end_ms=cue.end, settings=cue.settings))
                current[key].append(index)
            prior = current
            elapsed += seg.duration
        except (ValueError, OSError) as exc:
            raise InputError(f"{seg.uri} (sequence {seg.sequence}): {exc}") from exc
    order = sorted(range(len(output)), key=lambda i: output[i].start)
    entries = [dict(output_cue=n, start_ticks=output[i].start, end_ticks=output[i].end,
                    sources=sources[i]) for n, i in enumerate(order, 1)]
    ledger = dict(schema=1, ticks_per_second=90000, origin_policy="first-map" if origin_pts is None else "explicit-pts",
                  origin_pts_unwrapped=origin, segments=clocks, cues=entries,
                  copies_removed=sum(len(group) - 1 for group in sources))
    return render([output[i] for i in order]), ledger


def publish(bundle, vtt, ledger):
    if bundle.exists():
        raise InputError(f"output path already exists: {bundle}")
    with TemporaryDirectory(dir=bundle.parent, prefix=".clock-splice-") as tmp:
        staging = Path(tmp) / "bundle"
        staging.mkdir()
        (staging / "track.vtt").write_text(vtt, encoding="utf-8")
        (staging / "ledger.json").write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staging.rename(bundle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("playlist", type=Path, help="local .m3u8 media playlist")
    parser.add_argument("bundle", type=Path, help="new directory for track.vtt and ledger.json")
    parser.add_argument("--origin-pts", type=int, help="33-bit A/V PTS for output t=0 (default: first segment map MPEGTS)")
    args = parser.parse_args()
    try:
        vtt, ledger = reconstruct(args.playlist, args.origin_pts)
        publish(args.bundle, vtt, ledger)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"clock-splice: {exc}\n")
    print(f"{len(ledger['segments'])} segments, {len(ledger['cues'])} cues, "
          f"{ledger['copies_removed']} adjacent copies removed → {args.bundle}")


if __name__ == "__main__":
    main()
