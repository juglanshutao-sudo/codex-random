"""Read explicit file-local index marks, then allocate in integer PCM frames."""
import re
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath

from pcm import Invalid, SECTOR, chunks, inspect

POLICIES = ("previous", "next", "separate")


@dataclass
class Track:
    number: int
    pregap: int = 0
    has_pregap: bool = False
    marks: list = field(default_factory=list)


@dataclass
class Disc:
    sources: dict
    ledger: dict
    outputs: dict | None = None

    def read_span(self, row, offset=0, count=None):
        frames = row["frames"] - offset if count is None else count
        if self.outputs is not None:
            return chunks(self.outputs[row["output"]], row["output_start"]+offset, frames)
        return chunks(self.sources.get(row["source"]), (row["source_start"] or 0)+offset, frames)


def timestamp(token):
    match = re.fullmatch(r"([0-9]{2}):([0-5][0-9]):([0-7][0-9])", token)
    if not match or int(match[3]) >= 75:
        raise Invalid(f"invalid CUE time {token!r}, expected MM:SS:FF with FF < 75")
    m, s, sector = map(int, match.groups())
    return ((60*m+s)*75 + sector)*SECTOR


def file_path(root, name):
    parts = PureWindowsPath(name)
    if not name or parts.anchor or ".." in parts.parts:
        raise Invalid(f"expected a relative file inside the cue directory: {name!r}")
    path = root.joinpath(*parts.parts).resolve()
    if not path.is_relative_to(root):
        raise Invalid(f"file leaves cue directory: {name!r}")
    return path


def output_name(track, role, policy):
    if role != "program":
        if policy == "separate":
            return f"pregap-{track:02}.wav"
        if policy == "previous":
            return "lead-in.wav" if track == 1 else f"track-{track-1:02}.wav"
    return f"track-{track:02}.wav"


def read_sheet(cue, policy="previous", encoding="utf-8-sig"):
    if policy not in POLICIES:
        raise Invalid(f"unknown gap policy {policy!r}")
    root = cue.parent.resolve()
    tracks = []
    sources = {}
    seen_paths = set()
    used = set()
    active = track = None
    for number, line in enumerate(cue.read_text(encoding=encoding).splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        op = parts[0].upper()
        arg = parts[1] if len(parts) == 2 else ""
        try:
            if op in {"TITLE", "PERFORMER", "SONGWRITER", "REM", "ISRC", "CATALOG", "CDTEXTFILE"}:
                continue
            if op == "FILE":
                m = re.fullmatch(r'(?:"([^"]+)"|([^"\s]+))\s+WAVE', arg, re.I)
                if not m:
                    raise Invalid("expected FILE filename WAVE")
                active = m[1] or m[2]
                path = file_path(root, active)
                if path in seen_paths:
                    raise Invalid("duplicate FILE reference")
                seen_paths.add(path)
                sources[active] = inspect(path)
            elif op == "TRACK":
                m = re.fullmatch(r"([0-9]{2})\s+AUDIO", arg, re.I)
                if not active or not m or int(m[1]) != len(tracks)+1:
                    raise Invalid("expected consecutively numbered TRACK nn AUDIO starting at 01")
                track = Track(int(m[1]))
                tracks.append(track)
            elif op == "PREGAP":
                if not track or track.has_pregap or track.marks:
                    raise Invalid("PREGAP must appear once before the track's indices")
                track.pregap = timestamp(arg)
                track.has_pregap = True
            elif op == "INDEX":
                m = re.fullmatch(r"(00|01)\s+(\S+)", arg)
                if not track or not m:
                    raise Invalid("expected INDEX 00 or 01 within a track")
                ix, frame = int(m[1]), timestamp(m[2])
                if track.marks and ix <= track.marks[-1][0]:
                    raise Invalid("duplicate or out-of-order index")
                if frame >= sources[active].frames:
                    raise Invalid("index at or beyond file end")
                track.marks.append((ix, active, frame))
                used.add(active)
            else:
                raise Invalid(f"unsupported directive {op}")
        except (ValueError, OSError) as err:
            raise Invalid(f"{cue.name}:{number}: {err}") from err
    if not tracks or set(sources) != used:
        raise Invalid("missing tracks or FILE without an index")
    lengths = {name: audio.frames for name, audio in sources.items()}
    return Disc(sources, allocate(lengths, tracks, policy))


def allocate(lengths, tracks, policy):
    offsets = {}
    total = 0
    for name, size in lengths.items():
        if total % SECTOR:
            raise Invalid("intermediate WAVE ends between CD sectors")
        offsets[name] = total
        total += size
    marks = []
    for track in tracks:
        if not track.marks or track.marks[-1][0] != 1:
            raise Invalid(f"track {track.number:02} has no INDEX 01")
        for ix, name, local in track.marks:
            point = offsets[name]+local
            if not marks and point != 0:
                raise Invalid("unindexed prefix: start with explicit INDEX 00 or 01 at zero")
            if marks and point <= marks[-1][0]:
                raise Invalid("indices must advance on the concatenated source timeline")
            marks.append((point, track, ix, name, local))
    spans, indices, sizes = [], [], {}
    disc_pos = 0

    def emit(track, role, name, local, count):
        nonlocal disc_pos
        out = output_name(track, role, policy)
        spans.append(dict(track=track, role=role, disc_start=disc_pos,
                          frames=count, source=name, source_start=local,
                          output=out, output_start=sizes.get(out, 0)))
        sizes[out] = sizes.get(out, 0) + count
        disc_pos += count

    files = list(lengths)
    file_index = 0
    for i, (begin, track, ix, name, local) in enumerate(marks):
        if (ix, name, local) == track.marks[0] and track.pregap:
            emit(track.number, "synthetic-pregap", None, None, track.pregap)
        indices.append(dict(track=track.number, index=ix, disc_frame=disc_pos,
                            source=name, source_frame=local))
        end = marks[i+1][0] if i+1 < len(marks) else total
        cursor = begin
        while cursor < end:
            source = files[file_index]
            local = cursor - offsets[source]
            length = min(end-cursor, lengths[source]-local)
            emit(track.number, "recorded-pregap" if ix == 0 else "program",
                 source, local, length)
            cursor += length
            if local + length == lengths[source]:
                file_index += 1
    ledger = dict(format="index00/1", unit="stereo_pcm_frame", sample_rate=44100,
                  policy=policy, frames=disc_pos, sources=lengths,
                  indices=indices, spans=spans, output_frames=sizes)
    return ledger
