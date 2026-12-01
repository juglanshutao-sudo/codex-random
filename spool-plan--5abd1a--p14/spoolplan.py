#!/usr/bin/env python3
"""Compile and audit chapter deliveries from a PCM WAV master and UTF-8 cue sheet."""
import argparse
import csv
import hashlib
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as Q
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave

NS = 10**9
US = 10**6
NUMBER = r"(?:\d+/[1-9]\d*|\d+(?:\.\d+)?)"


class PlanError(ValueError):
    pass


@dataclass(frozen=True)
class Chapter:
    title: str
    start: Q
    end: Q


def timestamp(raw):
    if re.fullmatch(NUMBER, raw):
        return Q(raw)
    clock = re.fullmatch(r"(\d+):([0-5]\d):([0-5]\d(?:\.\d+)?)", raw)
    if clock:
        hours, minutes, seconds = clock.groups()
        return 3600 * int(hours) + 60 * int(minutes) + Q(seconds)
    frame = re.fullmatch(r"(\d+)@(" + NUMBER + ")", raw)
    if frame and Q(frame[2]) > 0:
        return Q(int(frame[1])) / Q(frame[2])
    raise PlanError(f"invalid timestamp {raw!r}")


@dataclass(frozen=True)
class Master:
    frames: int
    rate: int
    channels: int
    width: int
    digest: str

    @property
    def duration(self):
        return Q(self.frames, self.rate)


def inspect_master(path):
    digest = hashlib.sha256()
    total = 0
    with wave.open(str(path), "rb") as audio:
        frames, rate = audio.getnframes(), audio.getframerate()
        channels, width = audio.getnchannels(), audio.getsampwidth()
        if width not in (1, 2, 3, 4) or rate <= 0:
            raise PlanError("expected PCM WAV with 8, 16, 24 or 32-bit samples and a positive rate")
        while data := audio.readframes(65536):
            total += len(data)
            digest.update(data)
    expected = frames * channels * width
    if expected != total:
        raise PlanError(f"WAV header requires {expected} PCM bytes, read {total}; check the master for truncation or a partial frame")
    return Master(frames, rate, channels, width, digest.hexdigest())


def plan(sheet, master):
    duration = master.duration
    starts, titles = [], []
    with sheet.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE)
        if next(reader, None) != ["start", "title"]:
            raise PlanError("expected TSV header start<TAB>title")
        for line, row in enumerate(reader, 2):
            if len(row) != 2 or not row[1].strip() or any(ord(c) < 32 or ord(c) == 127 for c in row[1]):
                raise PlanError(f"line {line}: expected a timestamp and a single-line title")
            try:
                start = timestamp(row[0])
            except ValueError as exc:
                raise PlanError(f"line {line}: {exc}") from exc
            if (not starts and start != 0) or (starts and start <= starts[-1]) or start >= duration:
                raise PlanError(f"line {line}: first cue must be zero, subsequent cues increasing and before WAV end {duration}")
            starts.append(start)
            titles.append(row[1])
    if not starts:
        raise PlanError("at least one chapter is required")
    chapters = [Chapter(t, a, b) for t, a, b in zip(titles, starts, starts[1:] + [duration])]
    for i, row in enumerate(chapters, 1):
        if i < len(chapters) and row.title.endswith(chr(92)):
            raise PlanError(f"chapter {i}: FFmetadata treats a trailing backslash before another chapter as a continued line; revise the end of this title")
        if ticks(row.start, US) == ticks(row.end, US):
            raise PlanError(f"chapter {i} collapses at label precision (1 microsecond)")
    return chapters


def ticks(time, rate):
    value = time * rate
    return (2 * value.numerator + value.denominator) // (2 * value.denominator)


def label_time(time):
    whole, part = divmod(ticks(time, US), US)
    return f"{whole}.{part:06}"


def command(args):
    result = subprocess.run(args, capture_output=True)
    if result.returncode:
        raise PlanError(result.stderr.decode(errors="replace").strip() or f"{args[0]} failed")
    return result.stdout


def probe(path):
    demuxer = "ffmetadata" if path.suffix == ".ffmeta" else "matroska"
    return json.loads(command(["ffprobe", "-v", "error", "-f", demuxer, "-show_chapters",
                               "-of", "json", str(path.resolve())])).get("chapters", [])


def probe_rows(path):
    rows = []
    for item in probe(path):
        unit = Q(item["time_base"])
        rows.append(Chapter(item.get("tags", {}).get("title", ""), item["start"] * unit, item["end"] * unit))
    return rows


def labels(path):
    rows = []
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line, raw in enumerate(lines, 1):
        fields = raw.split("\t")
        if len(fields) != 3:
            raise PlanError(f"{path.name}:{line}: expected three tab-separated fields")
        if any(not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value) for value in fields[:2]):
            raise PlanError(f"{path.name}:{line}: label times must be decimal seconds")
        rows.append(Chapter(fields[2], Q(fields[0]), Q(fields[1])))
    return rows


def podcast_text(chapters):
    # Keep times as JSON numbers with the declared decimal precision.
    # json.dumps handles all title escaping, including quotes and Unicode.
    rows = []
    for row in chapters:
        title = json.dumps(row.title, ensure_ascii=False)
        rows.append(f'    {{"startTime": {label_time(row.start)}, "endTime": {label_time(row.end)}, "title": {title}}}')
    return '{\n  "version": "1.2.0",\n  "chapters": [\n' + ",\n".join(rows) + '\n  ]\n}\n'


def podcast_rows(path):
    def unique_keys(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise PlanError(f"{path.name}: duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal, parse_int=Decimal,
                      object_pairs_hook=unique_keys)
    if not isinstance(data, dict) or data.get("version") != "1.2.0" or not isinstance(data.get("chapters"), list):
        raise PlanError(f"{path.name}: expected a version 1.2.0 chapter list")
    rows = []
    for i, row in enumerate(data["chapters"], 1):
        if not isinstance(row, dict) or not isinstance(row.get("title"), str):
            raise PlanError(f"{path.name}: chapter {i} requires a title")
        for key in ("startTime", "endTime"):
            number = row.get(key)
            if not isinstance(number, Decimal) or not number.is_finite() or number < 0:
                raise PlanError(f"{path.name}: chapter {i} {key} must be a nonnegative JSON number")
        rows.append(Chapter(row["title"], Q(row["startTime"]), Q(row["endTime"])))
    return rows


def verify_audio(path, master):
    streams = json.loads(command(["ffprobe", "-v", "error", "-show_entries",
                                  "stream=codec_name,channels,sample_rate", "-of", "json",
                                  str(path.resolve())])).get("streams", [])
    codec = {1: "pcm_u8", 2: "pcm_s16le", 3: "pcm_s24le", 4: "pcm_s32le"}[master.width]
    if len(streams) != 1 or streams[0].get("codec_name") != codec or streams[0].get("channels") != master.channels or streams[0].get("sample_rate") != str(master.rate):
        raise PlanError(f"{path.name}: expected one {codec} stream, {master.channels} channels at {master.rate} Hz")
    actual = command(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path.resolve()), "-map", "0:a:0",
                      "-c:a", "copy", "-f", "hash", "-hash", "sha256", "-"]).decode().strip()
    if actual != "SHA256=" + master.digest:
        raise PlanError(f"{path.name}: PCM content differs from the WAV master")
    return {"codec": codec, "sample_rate": master.rate, "channels": master.channels, "frames": master.frames,
            "pcm_sha256": master.digest}


def audit(chapters, master, directory):
    output = {"chapters": len(chapters), "duration_seconds": str(chapters[-1].end), "files": {}}
    formats = [("chapters.ffmeta", probe_rows, NS), ("labels.txt", labels, US),
               ("podcast.json", podcast_rows, US), ("episode.mka", probe_rows, NS)]
    for filename, reader, rate in formats:
        rows = reader(directory / filename)
        if len(rows) != len(chapters):
            raise PlanError(f"{filename}: expected {len(chapters)} chapters, found {len(rows)}")
        drift = Q(0)
        for i, (wanted, got) in enumerate(zip(chapters, rows), 1):
            if wanted.title != got.title:
                raise PlanError(f"{filename}: chapter {i} title {got.title!r}, expected {wanted.title!r}")
            for key in ["start", "end"]:
                exact, actual = getattr(wanted, key), getattr(got, key)
                projected = Q(ticks(exact, rate), rate)
                if actual != projected:
                    raise PlanError(f"{filename}: chapter {i} {key} is {actual}s, expected {projected}s")
                drift = max(drift, abs(actual - exact))
        output["files"][filename] = {"quantum_seconds": str(Q(1, rate)), "max_abs_drift_seconds": str(drift)}
    output["audio"] = verify_audio(directory / "episode.mka", master)
    output["verified"] = True
    return output


def compile_plan(chapters, master_path, master, out):
    if out.exists():
        raise PlanError(f"output already exists: {out}; choose a new directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".spool-", dir=out.parent) as tmp:
        stage = Path(tmp) / "bundle"
        stage.mkdir()
        metadata = [";FFMETADATA1"]
        label_rows = []
        for row in chapters:
            escaped = re.sub(r"([\\;=#])", r"\\\1", row.title)
            metadata.extend(["[CHAPTER]", f"TIMEBASE=1/{NS}", f"START={ticks(row.start, NS)}",
                             f"END={ticks(row.end, NS)}", f"title={escaped}"])
            label_rows.append(f"{label_time(row.start)}\t{label_time(row.end)}\t{row.title}")
        meta = stage / "chapters.ffmeta"
        meta.write_text("\n".join(metadata), encoding="utf-8")
        (stage / "labels.txt").write_text("\n".join(label_rows) + "\n", encoding="utf-8")
        (stage / "podcast.json").write_text(podcast_text(chapters), encoding="utf-8")
        command(["ffmpeg", "-nostdin", "-v", "error", "-i", str(master_path.resolve()), "-f", "ffmetadata", "-i", str(meta),
                 "-map", "0:a:0", "-map_chapters", "1", "-c:a", "copy", "-f", "matroska", str(stage / "episode.mka")])
        report = audit(chapters, master, stage)
        (stage / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage.rename(out)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["compile", "audit"])
    cli.add_argument("sheet", type=Path, help="start and title columns, tab-separated")
    cli.add_argument("master", type=Path, help="PCM WAV master")
    cli.add_argument("bundle", type=Path, help="delivery directory (must be new for compile)")
    args = cli.parse_args()
    try:
        master = inspect_master(args.master)
        chapters = plan(args.sheet, master)
        if args.action == "compile":
            report = compile_plan(chapters, args.master, master, args.bundle)
        else:
            report = audit(chapters, master, args.bundle)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, wave.Error, EOFError, csv.Error, ZeroDivisionError) as exc:
        cli.exit(2, f"spoolplan: {exc}\n")


if __name__ == "__main__":
    main()
