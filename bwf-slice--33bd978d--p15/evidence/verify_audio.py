"""External media readers + independent byte checks for the mono and 5.1 reels."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/foley-reel.wav"


def check(*command):
    return subprocess.check_output([str(v) for v in command])


def cli(*args):
    return json.loads(check(sys.executable, ROOT / "bwfslice.py", *args))


def probe(path):
    return json.loads(check("ffprobe", "-v", "error", "-of", "json", "-show_entries",
                            "stream=channels,channel_layout,codec_name,duration_ts:format_tags=time_reference",
                            path))


def tail_cues(path):
    original = path.read_bytes()
    offset = 12
    selected = []
    while offset < len(original):
        tag, size = struct.unpack_from("<4sI", original, offset)
        next_offset = offset + 8 + size + size % 2
        if tag in (b"cue ", b"LIST"):
            selected.append(original[offset:next_offset])
        offset = next_offset
    return b"".join(selected)


def poly(source, destination):
    check("ffmpeg", "-v", "error", "-i", source, "-af",
          "pan=5.1|FL=c0|FR=0.75*c0|FC=0.5*c0|LFE=0.25*c0|BL=0.125*c0|BR=0.0625*c0",
          "-c:a", "pcm_s24le", "-write_bext", "1", destination)
    # The FFmpeg WAV muxer did not pass the input chapters back as RIFF cues.
    data = destination.read_bytes() + tail_cues(source)
    destination.write_bytes(data[:4] + struct.pack("<I", len(data) - 8) + data[8:])


def decoded(path, format_name):
    return check("ffmpeg", "-v", "error", "-i", path, "-f", format_name, "-")


def validate(path, directory, sample_format):
    package = directory / (path.stem + "-cuts")
    cli("split", path, package)
    report = cli("verify", package)
    base = int(probe(path)["format"]["tags"]["time_reference"])
    source_pcm = decoded(path, sample_format)
    position = 0
    concat = bytearray()
    for part in sorted(package.glob("take-*.wav")):
        tags = probe(part)
        stream = tags["streams"][0]
        frames = stream["duration_ts"]
        stamp = int(tags["format"]["tags"]["time_reference"])
        assert stamp == base + position
        print(part.name, stream["codec_name"], stream["channels"], stream.get("channel_layout", "unspecified"),
              "frames", frames, "start", stamp)
        concat.extend(decoded(part, sample_format))
        position += frames
    assert position == report["verified_frames"] and concat == source_pcm
    restored = directory / ("rejoined-" + path.name)
    cli("join", package, restored)
    assert restored.read_bytes() == path.read_bytes()
    print("matched PCM bytes", len(concat), "decoded SHA-256", hashlib.sha256(concat).hexdigest())
    print("byte-identical RIFF SHA-256", hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        validate(SOURCE, work, "s16le")
        if "--mono" not in sys.argv:
            multichannel = work / "surround.wav"
            poly(SOURCE, multichannel)
            validate(multichannel, work, "s24le")
