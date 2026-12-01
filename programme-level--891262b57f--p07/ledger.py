"""Measure programme audio tracks and write an immutable QC handoff directory."""
import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

FIELDS = ("programme", "date", "track", "file", "audio_index", "language", "profile")
COLUMNS = (*FIELDS, "stream_index", "tag_language", "channels", "sample_rate", "decoded_seconds",
           "integrated_lufs", "delta_lu", "true_peak_dbtp", "lra_lu", "status", "issues", "detail")
PROFILE_FIELDS = {"target_lufs", "tolerance_lu", "max_dbtp", "dual_mono"}


def load_profiles(path):
    profiles = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("profiles must be a nonempty JSON object")
    for key, p in profiles.items():
        if not key.strip() or not isinstance(p, dict) or set(p) != PROFILE_FIELDS:
            raise ValueError(f"invalid profile fields: {key!r}")
        for field in PROFILE_FIELDS - {"dual_mono"}:
            value = p[field]
            if type(value) not in (float, int) or not math.isfinite(value):
                raise ValueError(f"{key}.{field} must be finite")
        if type(p["dual_mono"]) is not bool or p["tolerance_lu"] < 0:
            raise ValueError(f"invalid mono flag or tolerance: {key}")
    return profiles


def load_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if not reader.fieldnames or sorted(reader.fieldnames) != sorted(FIELDS):
            raise ValueError("manifest columns must be " + ",".join(FIELDS))
        rows = list(reader)
    if not rows:
        raise ValueError("empty manifest")
    return rows


class MediaError(Exception):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(detail)


def process(args, phase):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace")
    if result.returncode:
        raise MediaError(phase, "\n".join(result.stderr.strip().splitlines()[-5:]))
    return result


def streams(path):
    if not path.is_file():
        raise MediaError("MISSING_FILE", "File is absent or is not a regular file.")
    result = process(["ffprobe", "-v", "error", "-select_streams", "a",
                      "-show_entries", "stream=index,channels,sample_rate,channel_layout:stream_tags=language",
                      "-of", "json", str(path)], "PROBE_ERROR")
    return json.loads(result.stdout)["streams"]


def finite(value):
    number = float(value)
    return number if math.isfinite(number) else None


def measure(path, index, dual_mono):
    filters = ("astats=measure_perchannel=none:measure_overall=Peak_level+Number_of_samples,"
               + "loudnorm=print_format=json:dual_mono=" + str(dual_mono).lower())
    result = process(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror",
                      "-i", str(path), "-map", f"0:{index}", "-af", filters, "-f", "null", "-"], "DECODE_ERROR")
    stats = re.search(r'\{\s*"input_i".*?\}', result.stderr, re.S)
    peak = re.search(r'\[Parsed_astats_[^\]]+\] Peak level dB: (\S+)', result.stderr)
    count = re.search(r'\[Parsed_astats_[^\]]+\] Number of samples: (\d+)', result.stderr)
    if not (stats and peak and count) or not int(count[1]):
        raise MediaError("NO_MEASUREMENT", "No complete measurement or decoded samples.")
    raw = json.loads(stats.group())
    return {"loudnorm": raw, "sample_peak_dbfs": peak[1], "samples_per_channel": int(count[1])}


def evaluate(row, raw, profile):
    stats = raw["loudnorm"]
    loudness = finite(stats["input_i"])
    peak = finite(stats["input_tp"])
    issues = row["issues"]
    row.update(raw=raw, integrated_lufs=loudness, true_peak_dbtp=peak, lra_lu=finite(stats["input_lra"]),
               decoded_seconds=round(raw["samples_per_channel"] / row["sample_rate"], 6))
    if loudness is None:
        issues.append("DIGITAL_SILENCE" if float(raw["sample_peak_dbfs"]) == -math.inf else "BELOW_GATE_OR_SHORT")
    else:
        delta = round(loudness - profile["target_lufs"], 10)
        row["delta_lu"] = delta
        if abs(delta) > profile["tolerance_lu"]:
            issues.append("LUFS_LOW" if delta < 0 else "LUFS_HIGH")
    if peak is not None and peak > profile["max_dbtp"]:
        issues.append("TRUE_PEAK_HIGH")
    if peak is None and loudness is not None:
        issues.append("PEAK_UNAVAILABLE")


def audit(source, manifest, profiles, probe_cache):
    row = {k: (source.get(k) or "").strip() for k in FIELDS}
    row.update(status="PASS", issues=[], detail="")
    try:
        if None in source or any(source.get(k) is None for k in FIELDS):
            raise ValueError("incorrect number of CSV fields")
        if any(not row[k] for k in FIELDS if k != "language"):
            raise ValueError("required field is empty")
        if date.fromisoformat(row["date"]).isoformat() != row["date"]:
            raise ValueError("use YYYY-MM-DD")
        if row["profile"] not in profiles or not re.fullmatch(r"[0-9]+", row["audio_index"]):
            raise ValueError("unknown profile or invalid zero-based audio_index")
        p = profiles[row["profile"]]
        path = (manifest.parent / row["file"]).resolve()
        if path not in probe_cache:
            probe_cache[path] = streams(path)
        audio = probe_cache[path]
        index = int(row["audio_index"])
        if index >= len(audio):
            raise MediaError("MISSING_STREAM", f"requested audio ordinal {index}; file has {len(audio)} audio streams")
        stream = audio[index]
        tag = stream.get("tags", {}).get("language", "")
        row.update(stream_index=stream["index"], tag_language=tag, channels=stream["channels"],
                   sample_rate=int(stream["sample_rate"]), layout=stream.get("channel_layout", "unknown"))
        if row["language"] and tag.lower() != row["language"].lower():
            row["issues"].append("LANGUAGE_MISMATCH")
        raw = measure(path, stream["index"], p["dual_mono"])
        evaluate(row, raw, p)
    except (ValueError, OverflowError) as e:
        row["issues"].append("INVALID_ROW")
        row["detail"] = str(e)
    except (MediaError, OSError) as e:
        row["issues"].append(e.code if isinstance(e, MediaError) else "IO_ERROR")
        row["detail"] = str(e)
    if row["issues"]:
        row["status"] = "HOLD"
    return row


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            values = {key: row.get(key) for key in COLUMNS}
            values["issues"] = "|".join(row["issues"])
            for key, value in values.items():
                if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                    values[key] = "'" + value
            writer.writerow(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("profiles", type=Path)
    parser.add_argument("output", type=Path, help="new output directory")
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("choose a new output directory")
        versions = {}
        for tool in ("ffmpeg", "ffprobe"):
            if not shutil.which(tool):
                raise ValueError(f"{tool} is missing")
            versions[tool] = subprocess.check_output([tool, "-version"], text=True).splitlines()[0]
        profiles = load_profiles(args.profiles)
        manifest_rows = load_rows(args.manifest)
        probe_cache = {}
        rows = [audit(row, args.manifest, profiles, probe_cache) for row in manifest_rows]
        issues = [r for r in rows if r["issues"]]
        digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        report = {"schema": 1, "tools": versions, "manifest_sha256": digest(args.manifest),
                  "profiles_sha256": digest(args.profiles), "profiles": profiles,
                  "counts": {"tracks": len(rows), "pass": len(rows) - len(issues), "hold": len(issues)},
                  "issue_counts": dict(Counter(i for r in rows for i in r["issues"])), "rows": rows}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
            stage = Path(temp) / "ready"
            stage.mkdir()
            (stage / "ledger.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
                                              + "\n", encoding="utf-8")
            write_csv(stage / "tracks.csv", rows)
            write_csv(stage / "exceptions.csv", issues)
            stage.rename(args.output)
        print(f"{len(rows)} tracks | {len(rows) - len(issues)} PASS | {len(issues)} HOLD | {args.output}")
        return int(bool(issues))
    except (ValueError, csv.Error, OSError, subprocess.CalledProcessError) as e:
        parser.exit(2, f"Input/output error: {e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
