#!/usr/bin/env python3
"""Audit embedded CUESHEET metadata in native FLAC files."""
import argparse
import csv
import json
import re
import struct
import sys
from fractions import Fraction

SHEET_HEADER = struct.Struct(">128sQB258sB")
TRACK = struct.Struct(">QB12sB13sB")
INDEX = struct.Struct(">QB3s")
MAX_SHEET = SHEET_HEADER.size + 255 * (TRACK.size + 255 * INDEX.size)


class ParseError(ValueError):
    def __init__(self, code, offset, message):
        super().__init__(message)
        self.code = code
        self.offset = offset


class Reader:
    def __init__(self, stream):
        self.stream = stream
        self.offset = 0

    def take(self, size):
        start = self.offset
        data = bytearray()
        while len(data) < size:
            chunk = self.stream.read(size - len(data))
            if not chunk:
                raise ParseError("flac.truncated", self.offset,
                                 f"Expected {size} bytes at byte {start}, received {len(data)}.")
            self.offset += len(chunk)
            data.extend(chunk)
        return data

    def skip(self, size):
        while size:
            chunk = min(size, 65536)
            self.take(chunk)
            size -= chunk


def issue(report, code, byte, message, severity="error"):
    report["issues"].append(dict(code=code, byte=byte, message=message, severity=severity))


def check_reserved(report, code, base, values):
    for i, value in enumerate(values):
        if value:
            issue(report, code, base + i, f"Reserved bits are set (0x{value:02x}).")
            return


def unpack(spec, data, pos, base):
    if len(data) < pos + spec.size:
        raise ParseError("cue.truncated", base + pos, f"Incomplete {spec.size}-byte CUESHEET record.")
    return spec.unpack_from(data, pos)


def seconds(sample, rate):
    return str(Fraction(sample, rate)) if rate else None


def streaminfo(data, base, report):
    packed = int.from_bytes(data[10:18], "big")
    blocks = struct.unpack(">HH", data[:4])
    frames = [int.from_bytes(data[p:p+3], "big") for p in (4, 7)]
    fields = dict(sample_rate=packed >> 44, channels=((packed >> 41) & 7) + 1,
                  bits_per_sample=((packed >> 36) & 31) + 1,
                  total_samples=(packed & ((1 << 36) - 1)) or None,
                  min_block_samples=blocks[0], max_block_samples=blocks[1],
                  min_frame_bytes=frames[0] or None, max_frame_bytes=frames[1] or None,
                  pcm_md5=data[18:].hex() if any(data[18:]) else None)
    if blocks[0] < 16 or blocks[1] < blocks[0]:
        issue(report, "stream.block_size", base, "Invalid STREAMINFO block size range.")
    if all(frames) and frames[0] > frames[1]:
        issue(report, "stream.frame_size", base + 4, "Minimum frame size exceeds maximum.")
    if fields["bits_per_sample"] < 4:
        issue(report, "stream.bit_depth", base + 12, "Bit depth falls below the FLAC minimum of four.")
    return fields


def parse_sheet(data, base, report):
    info = report["streaminfo"]
    rate = info["sample_rate"]
    raw_catalog, lead_in, flags, reserved, count = unpack(SHEET_HEADER, data, 0, base)
    cd = bool(flags & 128)
    tracks = []
    sheet = dict(byte=base, cd_da=cd, lead_in_samples=lead_in,
                 catalog=raw_catalog.rstrip(b"\0").decode("ascii", "backslashreplace"), tracks=tracks)
    if not re.fullmatch(rb"[ -~]*\x00*", raw_catalog):
        issue(report, "cue.catalog", base, "Catalog contains non-printable ASCII or embedded padding.")
    if cd and sheet["catalog"] and not re.fullmatch(r"[0-9]{13}", sheet["catalog"]):
        issue(report, "cd.catalog", base, "Populated CD catalog must contain 13 digits.")
    check_reserved(report, "cue.reserved", base + 136, bytes([flags & 127]) + reserved)
    if cd and (lead_in < 88200 or lead_in % 588):
        issue(report, "cd.lead_in", base + 128, "CD lead-in requires at least 88200 samples on a 588-sample boundary.")
    if not cd and lead_in:
        issue(report, "cue.non_cd_lead_in", base + 128, "Non-CD lead-in is normally zero.", "warning")
    if cd and (rate, info["channels"], info["bits_per_sample"]) != (44100, 2, 16):
        issue(report, "cd.audio_format", base + 136, "CD profile expects 44100 Hz, stereo, 16-bit PCM.")
    if not count or (cd and count > 100):
        issue(report, "cue.track_count", base + 395, "Track count must include the lead-out and respect the CD limit of 100.")
    pos = SHEET_HEADER.size
    seen = set()
    for i in range(count):
        byte = base + pos
        offset, number, isrc, flags, reserved, n = unpack(TRACK, data, pos, base)
        pos += TRACK.size
        leadout = i == count - 1
        end_number = 170 if cd else 255
        indexes = []
        track = dict(byte=byte, number=number, offset_sample=offset, seconds=seconds(offset, rate),
                     lead_out=leadout, isrc=isrc.rstrip(b"\0").decode("ascii", "backslashreplace"),
                     type="data" if flags & 128 else "audio", pre_emphasis=bool(flags & 64), indexes=indexes)
        tracks.append(track)
        if any(isrc) and not re.fullmatch(rb"[A-Za-z0-9]{12}", isrc):
            issue(report, "cue.isrc", byte + 9, "ISRC must be empty or 12 alphanumeric characters.")
        check_reserved(report, "cue.track_reserved", byte + 21, bytes([flags & 63]) + reserved)
        if not leadout and rate == 0 and track["type"] == "audio":
            issue(report, "stream.audio_rate", 18, f"Track {number} contains audio but STREAMINFO has no sample rate.")
        if number in seen:
            issue(report, "cue.duplicate_track", byte + 8, f"Track number {number} repeats.")
        seen.add(number)
        if leadout and number != end_number:
            issue(report, "cue.leadout_number", byte + 8, f"Expected lead-out track number {end_number}.")
        if not leadout and (number == 0 or number == end_number or (cd and number > 99)):
            issue(report, "cue.track_number", byte + 8, f"Invalid program track number {number}.")
        if cd and offset % 588:
            issue(report, "cd.track_alignment", byte, f"Track {number} offset falls between CD frames.")
        if (leadout and n) or (not leadout and not n) or (cd and n > 100):
            issue(report, "cue.index_count", byte + 35, "Invalid number of index points for this track.")
        for j in range(n):
            absolute_byte = base + pos
            relative, index, reserved = unpack(INDEX, data, pos, base)
            pos += INDEX.size
            check_reserved(report, "cue.index_reserved", absolute_byte + 9, reserved)
            if cd and relative % 588:
                issue(report, "cd.index_alignment", absolute_byte, f"Index {index} offset falls between CD frames.")
            if (j == 0 and index > 1) or (j and index != indexes[-1]["number"] + 1):
                issue(report, "cue.index_number", absolute_byte + 8, "Indexes must start at 00 or 01 and advance by one.")
            absolute = offset + relative
            indexes.append(dict(byte=absolute_byte, number=index, relative_sample=relative,
                                stream_sample=absolute, seconds=seconds(absolute, rate)))
    if pos != len(data):
        issue(report, "cue.trailing", base + pos, f"{len(data) - pos} unconsumed CUESHEET bytes.")
    check_timeline(tracks, info["total_samples"], report)
    return sheet


def check_timeline(tracks, total, report):
    for t, following in zip(tracks, tracks[1:]):
        end = following["offset_sample"]
        if t["offset_sample"] >= end:
            issue(report, "timeline.track_order", following["byte"], "Next track begins at or before its predecessor.")
        previous = -1
        for j, point in enumerate(t["indexes"]):
            position = point["stream_sample"]
            if j == 0 and point["relative_sample"]:
                issue(report, "timeline.first_index", point["byte"], "First index is displaced from its track offset.")
            if position <= previous or position >= end:
                issue(report, "timeline.index_range", point["byte"], "Index is unordered or outside its track interval.")
            previous = position
    if tracks and total is not None and tracks[-1]["offset_sample"] != total:
        issue(report, "timeline.leadout_length", tracks[-1]["byte"],
              f"Lead-out {tracks[-1]['offset_sample']} differs from STREAMINFO total {total}.")


def audit(stream):
    reader = Reader(stream)
    report = dict(schema_version=1, status="invalid", streaminfo=None, sheets=[], issues=[])
    try:
        if reader.take(4) != b"fLaC":
            raise ParseError("flac.signature", 0, "Expected a native FLAC signature (fLaC).")
        last = False
        while not last:
            start = reader.offset
            header = reader.take(4)
            last = bool(header[0] & 128)
            kind = header[0] & 127
            size = int.from_bytes(header[1:], "big")
            if start == 4 and kind != 0:
                raise ParseError("flac.first_block", start, "First metadata block must be STREAMINFO.")
            if kind == 0:
                if report["streaminfo"] is not None or size != 34:
                    raise ParseError("flac.streaminfo", start, "Expected a single 34-byte STREAMINFO block.")
                report["streaminfo"] = streaminfo(reader.take(size), start + 4, report)
            elif kind == 5:
                if size > MAX_SHEET:
                    raise ParseError("cue.size", start, "CUESHEET exceeds the maximum representable track and index records.")
                report["sheets"].append(parse_sheet(reader.take(size), start + 4, report))
            elif kind == 127:
                raise ParseError("flac.block_type", start, "Metadata block type 127 is forbidden.")
            else:
                reader.skip(size)
        report["audio_byte"] = reader.offset
        if not any(i["severity"] == "error" for i in report["issues"]):
            report["status"] = "ok" if report["sheets"] else "no_cuesheet"
    except ParseError as exc:
        issue(report, exc.code, exc.offset, str(exc))
    return report


def display(report):
    info = report["streaminfo"]
    print(f"FLAC Cuesmith  |  {report['status']}")
    if info:
        total = info["total_samples"] if info["total_samples"] is not None else "unknown"
        print(f"{info['sample_rate']} Hz   {info['channels']} ch   {info['bits_per_sample']} bit   {total} samples/channel")
    for sheet in report["sheets"]:
        print(f"\n{'CD-DA' if sheet['cd_da'] else 'General'} cue @ byte {sheet['byte']}   lead-in {sheet['lead_in_samples']} samples")
        print("Track  Index    Track base   Relative   Stream sample   Exact seconds")
        for t in sheet["tracks"]:
            for point in t["indexes"]:
                print(f"{t['number']:>5}  {point['number']:02}     {t['offset_sample']:>11} {point['relative_sample']:>10} "
                      f"{point['stream_sample']:>15}   {point['seconds'] or 'unknown'}")
            if t["lead_out"]:
                print(f"{t['number']:>5}  OUT    {t['offset_sample']:>11} {'-':>10} {t['offset_sample']:>15}   {t['seconds'] or 'unknown'}")
    for entry in report["issues"]:
        print(f"{entry['severity']}  {entry['code']}  @ byte {entry['byte']}  {entry['message']}")
    if report["status"] == "no_cuesheet":
        print("No native CUESHEET metadata block found.")


def write_regions(report, destination):
    """One half-open [start, stop) interval per index, ending at its next boundary."""
    writer = csv.writer(destination, lineterminator="\n")
    writer.writerow(("sheet_byte", "track", "index", "role", "start_sample", "stop_sample",
                     "length_samples", "start_seconds", "stop_seconds", "duration_seconds", "cd_file_msf"))
    rate = report["streaminfo"]["sample_rate"]
    for sheet in report["sheets"]:
        tracks = sheet["tracks"]
        for track, following in zip(tracks, tracks[1:]):
            indexes = track["indexes"]
            for i, point in enumerate(indexes):
                start = point["stream_sample"]
                stop = indexes[i + 1]["stream_sample"] if i + 1 < len(indexes) else following["offset_sample"]
                msf = ""
                if sheet["cd_da"]:
                    minutes, frames = divmod(start // 588, 75 * 60)
                    sec, frame = divmod(frames, 75)
                    msf = f"{minutes:02}:{sec:02}:{frame:02}"
                number = point["number"]
                role = "pregap" if number == 0 and sheet["cd_da"] else "index"
                writer.writerow((sheet["byte"], track["number"], f"{number:02}", role, start, stop,
                                 stop - start, point["seconds"], seconds(stop, rate), seconds(stop - start, rate), msf))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="native FLAC file, or - for stdin")
    formats = parser.add_mutually_exclusive_group()
    formats.add_argument("--csv", action="store_true", help="export validated half-open index regions")
    formats.add_argument("--json", action="store_true", help="emit a machine-readable audit with byte locations")
    args = parser.parse_args(argv)
    try:
        if args.file == "-":
            report = audit(sys.stdin.buffer)
        else:
            with open(args.file, "rb") as stream:
                report = audit(stream)
    except OSError as exc:
        print(f"cuesmith: {exc}", file=sys.stderr)
        return 2
    if args.csv:
        for entry in report["issues"]:
            print(f"{entry['severity']}: {entry['code']} at byte {entry['byte']}: {entry['message']}", file=sys.stderr)
        if report["status"] == "ok":
            write_regions(report, sys.stdout)
        elif report["status"] == "no_cuesheet":
            print("No native CUESHEET metadata block found.", file=sys.stderr)
    elif args.json:
        print(json.dumps(report, indent=2))
    else:
        display(report)
    return {"invalid": 1, "ok": 0, "no_cuesheet": 3}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
