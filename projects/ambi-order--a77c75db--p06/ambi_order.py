"""Convert first-order FuMa and ACN/SN3D ambisonic PCM wave files."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, localcontext
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import uuid
import wave

ORDER = {"fuma": "WXYZ", "ambix": "WYZX"}
PCM = uuid.UUID("00000001-0000-0010-8000-00aa00389b71").bytes_le
AMB_PCM = uuid.UUID("00000001-0721-11d3-8644-c8c1ca000000").bytes_le
BLOCK_FRAMES = 8192


@dataclass(frozen=True)
class Source:
    bits: int
    rate: int
    offset: int
    size: int
    mask: int
    guid_fuma: bool

    @property
    def frames(self):
        return self.size // (4 * (self.bits // 8))


def inspect_wave(stream):
    length = os.fstat(stream.fileno()).st_size
    header = stream.read(12)
    if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WAVE":
        raise ValueError("expected little-endian RIFF/WAVE (RF64 and compressed files are unsupported)")
    end = 8 + int.from_bytes(header[4:8], "little")
    if end != length:
        raise ValueError("RIFF length does not match file size")
    fmt = None
    data = None
    while stream.tell() < end:
        raw = stream.read(8)
        if len(raw) != 8:
            raise ValueError("truncated RIFF chunk header")
        tag, size = struct.unpack("<4sI", raw)
        offset = stream.tell()
        following = offset + size + (size & 1)
        if following > end:
            raise ValueError("chunk extends beyond RIFF boundary")
        if tag == b"fmt ":
            if fmt is not None:
                raise ValueError("multiple fmt chunks")
            fmt = stream.read(min(40, size))
            if len(fmt) < 16 or len(fmt) == 17:
                raise ValueError("incomplete fmt chunk")
            if len(fmt) >= 18 and 18 + struct.unpack_from("<H", fmt, 16)[0] > size:
                raise ValueError("fmt extension exceeds chunk")
        elif tag == b"data":
            if fmt is None:
                raise ValueError("data chunk precedes its format description")
            if data is not None:
                raise ValueError("multiple data chunks")
            data = offset, size
        stream.seek(following)
    if fmt is None or data is None:
        raise ValueError("missing fmt or data chunk")
    tag, channels, rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", fmt)
    mask = 0
    guid_fuma = False
    if tag == 0xfffe:
        if len(fmt) < 40 or struct.unpack_from("<H", fmt, 16)[0] < 22:
            raise ValueError("incomplete extensible format")
        valid_bits, mask = struct.unpack_from("<HI", fmt, 18)
        if fmt[24:40] not in (PCM, AMB_PCM) or valid_bits != bits:
            raise ValueError("extensible format requires full-width integer PCM")
        guid_fuma = fmt[24:40] == AMB_PCM
    elif tag != 1:
        raise ValueError("expected signed integer PCM")
    if channels != 4 or bits not in (16, 24, 32):
        raise ValueError("expected 4 channels of 16-, 24-, or 32-bit PCM")
    if not rate or align != 4 * (bits // 8) or byte_rate != rate * align or data[1] % align:
        raise ValueError("inconsistent PCM rate, frame alignment or byte count")
    return Source(bits, rate, *data, mask, guid_fuma)


def scale_w(sample, forward):
    """Nearest integer to w*sqrt(2) or w/sqrt(2), exact at every supported depth."""
    numerator = sample * sample
    denominator = 1 if forward else 2
    if forward:
        numerator *= 2
    floor = math.isqrt(numerator // denominator)
    rounded = floor + (4 * numerator > denominator * (2 * floor + 1) ** 2)
    # Rationalizing avoids loss of precision from subtracting two close floats.
    error = 0.0
    if sample:
        error = abs(numerator - denominator * rounded**2) / (
            denominator * (math.sqrt(numerator / denominator) + rounded))
    return (-rounded if sample < 0 else rounded), error


def process(stream, info, convention, output=None):
    forward = convention == "fuma"
    width = info.bits // 8
    minimum = -(1 << (info.bits - 1))
    maximum = -minimum - 1
    input_peaks = [0] * 4
    output_peaks = [0] * 4
    source_hash = hashlib.sha256()
    converted_hash = hashlib.sha256()
    first_clip = None
    clips = 0
    rounded_count = 0
    error_peak = 0.0
    unbounded_peak = 0
    stream.seek(info.offset)
    frame = 0
    while frame < info.frames:
        count = min(info.frames - frame, BLOCK_FRAMES)
        raw = stream.read(count * width * 4)
        if len(raw) != count * width * 4:
            raise ValueError("audio data truncated while reading")
        source_hash.update(raw)
        block = bytearray(len(raw))
        for i in range(0, len(raw), width * 4):
            channels = [int.from_bytes(raw[p:p+width], "little", signed=True)
                        for p in range(i, i + width * 4, width)]
            w, a, b, c = channels
            scaled, error = scale_w(w, forward)
            unbounded_peak = max(unbounded_peak, abs(scaled))
            error_peak = max(error_peak, error)
            rounded_count += int(w != 0)
            if scaled < minimum or scaled > maximum:
                if first_clip is None:
                    first_clip = frame
                clips += 1
                scaled = min(max(scaled, minimum), maximum)
            converted = (scaled, b, c, a) if forward else (scaled, c, a, b)
            for channel in range(4):
                input_peaks[channel] = max(input_peaks[channel], abs(channels[channel]))
                output_peaks[channel] = max(output_peaks[channel], abs(converted[channel]))
                p = i + channel * width
                block[p:p+width] = converted[channel].to_bytes(width, "little", signed=True)
            frame += 1
        converted_hash.update(block)
        if output is not None:
            output.writeframesraw(block)
    destination = "ambix" if forward else "fuma"
    return {"schema": 1, "from": convention, "to": destination, "input_order": ORDER[convention],
            "output_order": ORDER[destination], "frames": frame, "sample_rate_hz": info.rate,
            "bits_per_sample": info.bits, "input_speaker_mask": info.mask,
            "input_peak_lsb": dict(zip(ORDER[convention], input_peaks)),
            "output_peak_lsb": dict(zip(ORDER[destination], output_peaks)),
            "unclamped_w_peak_lsb": unbounded_peak, "clipped_w_samples": clips,
            "first_clip_frame": first_clip, "rounded_w_samples": rounded_count,
            "max_rounding_error_lsb": error_peak, "input_pcm_sha256": source_hash.hexdigest(),
            "output_pcm_sha256": converted_hash.hexdigest()}


def audit(source, info, convention, target_path):
    """Compare PCM frames with an independent high-precision scalar reference."""
    dest_order = "WYZX" if convention == "fuma" else "WXYZ"
    with target_path.open("rb") as target, localcontext() as context:
        other = inspect_wave(target)
        if (info.frames, info.bits, info.rate) != (other.frames, other.bits, other.rate):
            raise ValueError("target frame count, sample rate or bit depth differs from source")
        if other.guid_fuma and dest_order != "WXYZ":
            raise ValueError("target carries FuMa GUID instead of intended AmbiX convention")
        source.seek(info.offset)
        target.seek(other.offset)
        context.prec = 80
        gain = Decimal(2).sqrt()
        if convention == "ambix":
            gain = 1 / gain
        upper = (1 << (info.bits - 1)) - 1
        lower = -upper - 1
        width = info.bits // 8
        first = None
        mismatch = 0
        clips = 0
        for start in range(0, info.frames, BLOCK_FRAMES):
            nframes = min(BLOCK_FRAMES, info.frames - start)
            size = nframes * 4 * width
            original, actual = source.read(size), target.read(size)
            if len(original) != size or len(actual) != size:
                raise ValueError("truncated PCM while auditing")
            for index in range(nframes):
                offset = index * 4 * width
                reference = {}
                for axis, component in enumerate(ORDER[convention]):
                    p = offset + axis * width
                    reference[component] = int.from_bytes(original[p:p+width], "little", signed=True)
                w = round(Decimal(reference["W"]) * gain)
                clips += int(w > upper or w < lower)
                reference["W"] = min(max(w, lower), upper)
                for axis, component in enumerate(dest_order):
                    p = offset + axis * width
                    observed = int.from_bytes(actual[p:p+width], "little", signed=True)
                    if reference[component] != observed:
                        mismatch += 1
                        if first is None:
                            first = {"frame": start + index, "component": component,
                                     "expected": reference[component], "actual": observed}
    return {"schema": 1, "action": "audit", "matches": mismatch == 0, "frames": info.frames,
            "mismatched_samples": mismatch, "first_mismatch": first, "clipped_w_samples": clips,
            "comparison": "80-digit Decimal, nearest integer, saturated to target range"}


def run(args):
    with args.source.open("rb") as stream:
        info = inspect_wave(stream)
        if info.guid_fuma and args.convention != "fuma":
            raise ValueError("legacy B-format GUID identifies FuMa; --from ambix conflicts")
        if args.to == args.convention:
            raise ValueError("choose different input and output conventions")
        if args.action == "audit":
            return audit(stream, info, args.convention, args.destination)
        if args.action == "scan":
            report = process(stream, info, args.convention)
            return {**report, "action": "scan", "clip_policy": "predict-saturation"}
        if os.path.lexists(args.destination):
            raise ValueError(f"destination already exists: {args.destination}")
        # Stage in the same directory. link() publishes atomically and never replaces a name.
        with tempfile.NamedTemporaryFile(dir=args.destination.parent, prefix=".ambi-order-") as tmp:
            with wave.open(tmp, "wb") as out:
                out.setparams((4, info.bits // 8, info.rate, info.frames, "NONE", ""))
                report = process(stream, info, args.convention, out)
            if report["clipped_w_samples"] and args.clip == "reject":
                raise ValueError(f'{report["clipped_w_samples"]} W samples would clip; first at frame '
                                 f'{report["first_clip_frame"]}. Use scan for details or --clip saturate.')
            tmp.flush()
            os.fsync(tmp.fileno())
            os.link(tmp.name, args.destination)
        return {**report, "action": "convert", "clip_policy": args.clip}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name, help_text in (("scan", "predict target peaks and clipped frames"),
                            ("convert", "write a new four-channel PCM WAV"),
                            ("audit", "compare an output file against the input with a Decimal oracle")):
        command = sub.add_parser(name, help=help_text)
        command.add_argument("source", type=Path)
        if name in ("convert", "audit"):
            command.add_argument("destination", type=Path)
        if name == "convert":
            command.add_argument("--clip", choices=("reject", "saturate"), default="reject")
        command.add_argument("--from", dest="convention", choices=ORDER, required=True,
                             help="source B-format convention from the recording or session notes")
        command.add_argument("--to", choices=ORDER, help="default: the other convention")
    try:
        report = run(parser.parse_args())
        print(json.dumps(report, indent=2))
        if report.get("matches") is False:
            return 1
    except (ValueError, OSError, wave.Error) as exc:
        print(f"ambi-order: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
