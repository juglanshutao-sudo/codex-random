#!/usr/bin/env python3
"""Compile and audit chapter deliveries from a PCM WAV master and UTF-8 cue sheet."""
import argparse
import csv
from dataclasses import dataclass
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


def plan(sheet, master):
    with wave.open(str(master), "rb") as audio:
        duration = Q(audio.getnframes(), audio.getframerate())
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
    return json.loads(command(["ffprobe", "-v", "error", "-show_chapters", "-of", "json", str(path.resolve())])).get("chapters", [])


def probe_rows(path):
    rows = []
    for item in probe(path):
        unit = Q(item["time_base"])
        rows.append(Chapter(item.get("tags", {}).get("title", ""), item["start"] * unit, item["end"] * unit))
    return rows


def labels(path):
    rows = []
    for line, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = raw.split("\t")
        if len(fields) != 3:
            raise PlanError(f"{path.name}:{line}: expected three tab-separated fields")
        rows.append(Chapter(fields[2], Q(fields[0]), Q(fields[1])))
    return rows


def audit(chapters, directory):
    output = {"chapters": len(chapters), "duration_seconds": str(chapters[-1].end), "files": {}}
    for filename, reader, rate in [("chapters.ffmeta", probe_rows, NS), ("labels.txt", labels, US), ("episode.mka", probe_rows, NS)]:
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
    output["verified"] = True
    return output


def compile_plan(chapters, master, out):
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
        meta.write_text("\n".join(metadata) + "\n", encoding="utf-8")
        (stage / "labels.txt").write_text("\n".join(label_rows) + "\n", encoding="utf-8")
        command(["ffmpeg", "-nostdin", "-v", "error", "-i", str(master.resolve()), "-f", "ffmetadata", "-i", str(meta),
                 "-map", "0:a:0", "-map_chapters", "1", "-c:a", "copy", "-f", "matroska", str(stage / "episode.mka")])
        report = audit(chapters, stage)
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
        chapters = plan(args.sheet, args.master)
        if args.action == "compile":
            report = compile_plan(chapters, args.master, args.bundle)
        else:
            report = audit(chapters, args.bundle)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, wave.Error, EOFError, csv.Error, ZeroDivisionError) as exc:
        cli.exit(2, f"spoolplan: {exc}\n")


if __name__ == "__main__":
    main()
