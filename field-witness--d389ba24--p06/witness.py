#!/usr/bin/env python3
"""Field Witness: read-only, time-local field-order triage."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ORDERS = ("tff", "bff", "progressive", "undetermined")
# Field order concerns display order (second letter) in ffprobe's coded/displayed notation.
HEADER = {"tt": "tff", "bt": "tff", "bb": "bff", "tb": "bff", "progressive": "progressive"}
SCHEMA = "field-witness/1"
POLICY = {"min_motion_y": 1.0, "min_decisive_frames": 6, "min_decisive_fraction": 0.4,
          "min_dominance": 0.90}
FILTER = "format=yuv420p,settb=1/1000000,setpts=PTS-STARTPTS,idet,signalstats,metadata=print:file=-"
FRAME = re.compile(r"^frame:\s*(\d+)\s+pts:\s*(-?\d+)\s")


def frames(lines):
    """Extract per-frame evidence without materializing ffmpeg's full metadata dump."""
    current = None
    for line in lines:
        if line.startswith("frame:"):
            if current is not None:
                yield checked(current)
            match = FRAME.match(line)
            if not match:
                raise ValueError("Missing or invalid presentation timestamp")
            current = {"index": int(match[1]), "pts_us": int(match[2])}
        elif current is not None:
            key, _, value = line.strip().partition("=")
            if key == "lavfi.idet.single.current_frame":
                current["order"] = value
            elif key == "lavfi.signalstats.YDIF":
                current["motion"] = float(value)
    if current is not None:
        yield checked(current)


def checked(frame):
    if frame.get("order") not in ORDERS or not (0 <= frame.get("motion", -1) <= 255):
        raise ValueError("Incomplete decoded-frame evidence")
    return frame


def reduce_window(number, bucket, header, window_us):
    votes, moving, first, last = bucket
    observations = sum(votes.values())
    eligible = sum(moving[k] for k in ORDERS[:3])
    winner = max(ORDERS[:3], key=lambda k: moving[k])
    strength = moving[winner] / eligible if eligible else 0
    if eligible < POLICY["min_decisive_frames"] or eligible / observations < POLICY["min_decisive_fraction"]:
        result = "insufficient"
    elif strength < POLICY["min_dominance"]:
        result = "divided"
    else:
        result = winner
    if result in ("insufficient", "divided"):
        assessment = "review-evidence"
    elif not header:
        assessment = "review-missing-tag"
    elif result != header:
        assessment = "review-conflict"
    else:
        assessment = "consistent"
    return {"window_start_us": number * window_us, "window_end_us": (number + 1) * window_us,
            "first_pts_us": first, "last_pts_us": last, "frames": observations,
            "raw": {k: votes[k] for k in ORDERS}, "moving": {k: moving[k] for k in ORDERS},
            "decisive": eligible, "dominance": round(strength, 4), "observed": result, "assessment": assessment}


def summarize(sequence, window_us, header):
    windows = []
    current = None
    previous = -1
    for expected, frame in enumerate(sequence):
        pts = frame["pts_us"]
        if frame["index"] != expected or pts < previous or (expected == 0 and pts != 0):
            raise ValueError("Non-sequential frames or timestamps in decoded stream")
        previous = pts
        number = pts // window_us
        if number != current:
            if current is not None:
                windows.append(reduce_window(current, bucket, header, window_us))
            bucket = [Counter(), Counter(), pts, pts]
            current = number
        bucket[0][frame["order"]] += 1
        if frame["motion"] >= POLICY["min_motion_y"]:
            bucket[1][frame["order"]] += 1
        bucket[3] = pts
    if current is None:
        raise ValueError("Video contains no decodable frames")
    windows.append(reduce_window(current, bucket, header, window_us))
    return windows


def capture(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError(result.stderr.strip()[-1200:] or "External tool failed")
    return result.stdout


def scan(source, seconds):
    source = Path(source).resolve(strict=True)
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    info = json.loads(capture(["ffprobe", "-v", "error", "-select_streams", "V:0", "-show_entries",
        "stream=index,codec_name,width,height,field_order,avg_frame_rate", "-of", "json", str(source)]))
    if not info.get("streams"):
        raise ValueError("No video stream (cover images excluded)")
    stream = info["streams"][0]
    command = ["ffmpeg", "-nostdin", "-nostats", "-v", "error", "-xerror", "-noautorotate",
               "-i", str(source), "-map", f"0:{stream['index']}", "-filter_threads", "1", "-vf", FILTER,
               "-fps_mode", "passthrough", "-an", "-sn", "-dn", "-f", "null", "-"]
    with tempfile.TemporaryFile() as errors, subprocess.Popen(command, stdout=subprocess.PIPE,
            stderr=errors, text=True, encoding="utf-8") as process:
        try:
            windows = summarize(frames(process.stdout), seconds * 1_000_000, HEADER.get(stream.get("field_order")))
        except BaseException:
            process.kill()
            raise
        if process.wait():
            errors.seek(0)
            raise ValueError(errors.read()[-1200:].decode(errors="replace") or "Decode failed")
    return {"source_name": source.name, "sha256": digest, "stream": stream, "windows": windows,
            "observed_orders": sorted({w["observed"] for w in windows if w["observed"] in ORDERS[:3]}),
            "frames": sum(w["frames"] for w in windows)}


@contextmanager
def new_file(path):
    """Publish complete output atomically; concurrent invocations cannot clobber it."""
    path = Path(path)
    tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", dir=path.parent, delete=False)
    try:
        with tmp:
            yield tmp
        os.link(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def rows(report):
    for source in report["sources"]:
        for w in source["windows"]:
            yield [source["source_name"], w["first_pts_us"], w["last_pts_us"], source["stream"].get("field_order", "unknown"),
                   w["observed"], w["assessment"], w["frames"], w["decisive"], w["dominance"]]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("scan", help="decode each first non-cover video stream and save JSON")
    s.add_argument("source", nargs="+")
    s.add_argument("--window", type=int, default=5, help="window length in seconds, default 5")
    s.add_argument("-o", "--output", required=True, help="new JSON report path")
    r = sub.add_parser("report", help="reopen saved evidence and write a CSV worklist to stdout")
    r.add_argument("json_file")
    r.add_argument("--review-only", action="store_true")
    args = p.parse_args()
    try:
        if args.action == "scan":
            if not 1 <= args.window <= 3600:
                raise ValueError("Window must be 1–3600 seconds")
            if Path(args.output).exists():
                raise ValueError("Output already exists; choose a new filename")
            sources = [scan(src, args.window) for src in args.source]
            result = {"schema": SCHEMA, "ffmpeg": capture(["ffmpeg", "-version"]).splitlines()[0],
                      "window_seconds": args.window, "policy": POLICY, "sources": sources}
            with new_file(args.output) as f:
                json.dump(result, f, indent=2, ensure_ascii=False, allow_nan=False)
                f.write("\n")
            for src in sources:
                print(f"{src['source_name']}  {src['frames']} frames; orders {', '.join(src['observed_orders']) or 'uncertain'}")
        else:
            report = json.loads(Path(args.json_file).read_text())
            if report["schema"] != SCHEMA:
                raise ValueError("Unsupported report schema")
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["source", "first_pts_us", "last_pts_us", "header", "observed", "assessment", "frames", "decisive", "dominance"])
            for row in rows(report):
                if not args.review_only or row[5] != "consistent":
                    writer.writerow(row)
    except (OSError, ValueError, TypeError, KeyError) as e:
        p.exit(2, f"field-witness: {e}\n")


if __name__ == "__main__":
    main()
