"""Prepare physical MP3 excerpts for readers that run through a shared SMIL source."""

from array import array
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_DOWN
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from book import clock, require

PCM_LIMIT = 1024**3
MP3_RATES = {8000, 11025, 12000, 16000, 22050, 24000, 32000, 44100, 48000}


@dataclass
class Excerpt:
    path: Path
    rate: int
    first: int
    stop: int

    @property
    def duration(self):
        return sample_seconds(self.stop - self.first, self.rate)


def run(command):
    proc = subprocess.run(command, capture_output=True, text=True)
    require(proc.returncode == 0, f"{command[0]} 失败：{proc.stderr.strip()[-1200:]}")
    return proc.stdout


def ff(*args):
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", *map(str, args)])


def pcm_bounds(clip, rate):
    def point(value):
        return int((clock(value) * rate).to_integral_value(rounding=ROUND_CEILING))

    return point(clip["begin"]), point(clip["end"])


def can_copy(entries, all_old, positions, frame_count, rate, channels, pcm):
    """Copy a single uninterrupted, fully retained source with at most a quiet codec tail."""
    if [r["source"] for _, r in entries] != all_old or not all_old:
        return False
    indices = [i for i, _ in entries]
    if (
        indices != list(range(indices[0], indices[0] + len(indices)))
        or len({r["chapter"] for _, r in entries}) != 1
    ):
        return False
    if positions[0][0] or any(left[1] != right[0] for left, right in zip(positions, positions[1:])):
        return False
    last = positions[-1][1]
    if (frame_count - last) * 1000 > 120 * rate:
        return False
    with pcm.open("rb") as f:
        f.seek(last * channels * 2)
        tail = array("h", f.read())
    if sys.byteorder != "little":
        tail.byteswap()
    return max(map(abs, tail), default=0) <= 64


def encode(pcm, out, rate, channels, first, stop):
    width = channels * 2
    window = out.with_suffix(".raw")
    left = (stop - first) * width
    with pcm.open("rb") as src, window.open("wb") as dest:
        src.seek(first * width)
        while left:
            chunk = src.read(min(left, 1024**2))
            require(chunk, "音频区间读取不完整")
            dest.write(chunk)
            left -= len(chunk)
    ff(
        "-f",
        "s16le",
        "-ar",
        rate,
        "-ac",
        channels,
        "-i",
        window,
        "-map_metadata",
        "-1",
        "-codec:a",
        "libmp3lame",
        "-q:a",
        "2",
        "-write_xing",
        "1",
        out,
    )
    # Seekable MP3 output carries encoder delay/padding metadata. Verify actual decoded length.
    ff("-i", out, "-map", "0:a:0", "-f", "s16le", window)
    require(window.stat().st_size == (stop - first) * width, "输出 MP3 不能精确回读区间长度")
    window.unlink()


def sample_seconds(frames, rate):
    # Rounding down keeps ceil(timestamp * rate) on the same sample on reimport.
    return (Decimal(frames) / rate).quantize(Decimal(".000000001"), rounding=ROUND_DOWN).normalize()


def decode_source(data, mime, work):
    original = work / "source.media"
    original.write_bytes(data)
    demuxer = "mp3" if mime == "audio/mpeg" else "mov"
    input_options = ["-protocol_whitelist", "file", "-f", demuxer]
    info = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                *input_options,
                "-show_entries",
                "stream=codec_type,codec_name,sample_rate,channels",
                "-of",
                "json",
                str(original),
            ]
        )
    )
    streams = info["streams"]
    require(
        len(streams) == 1
        and streams[0]["codec_name"] in ("mp3", "aac")
        and streams[0]["codec_type"] == "audio",
        "兼容导出只支持单轨 MP3 或 AAC",
    )
    rate = int(streams[0]["sample_rate"])
    channels = int(streams[0]["channels"])
    require(rate in MP3_RATES and channels in (1, 2), "兼容导出需要 MP3 原生采样率和单声道或立体声")
    pcm = work / "source.raw"
    ff(*input_options, "-i", original, "-map", "0:a:0", "-f", "s16le", "-fs", PCM_LIMIT + 65536, pcm)
    size = pcm.stat().st_size
    require(size <= PCM_LIMIT and size % (channels * 2) == 0, "单轨解码工作量超出 1 GiB 或样本不完整")
    frames = size // (channels * 2)
    original.unlink()
    return pcm, rate, channels, frames


def natural_end(data, mime):
    with tempfile.TemporaryDirectory() as tmp:
        _, rate, _, frames = decode_source(data, mime, Path(tmp))
        return format(sample_seconds(frames, rate), "f") + "s"


def prepare(old, new, rows, work):
    """Only return replacements. The ordinary serializer copies fully retained sources."""
    old_audio = {name for name, mime in old.types.items() if mime.startswith("audio/")}
    require(
        not any(t.startswith(("audio/", "video/")) for t in new.types.values())
        and not any(
            Path(n).suffix.lower() in {".mp3", ".m4a", ".mp4", ".aac", ".wav", ".flac", ".ogg", ".opus"}
            for n in new.files
        ),
        "兼容模式需要不含既有媒体的文字新版",
    )
    hashes = {hashlib.sha256(old.files[name]).digest() for name in old_audio}
    require(
        not any(hashlib.sha256(raw).digest() in hashes for raw in new.files.values()),
        "新版已携带来源录音的副本；请提供不含该素材的文字 EPUB",
    )
    old_refs = defaultdict(list)
    for chapter in old.chapters.values():
        for seg in chapter:
            old_refs[seg.clips[0]["audio"]].append(seg.key)
    groups = defaultdict(list)
    for i, r in enumerate(r for r in rows if r["clips"]):
        groups[r["clips"][0]["audio"]].append((i, r))
    excerpts = {}
    for source, entries in groups.items():
        pcm, rate, channels, frames = decode_source(old.files[source], old.types[source], work)
        positions = [pcm_bounds(r["clips"][0], rate) for _, r in entries]
        require(
            all(0 <= a < b <= frames for a, b in positions), f"裁点超出解码样本或区间短于一个样本：{source}"
        )
        if not can_copy(entries, old_refs[source], positions, frames, rate, channels, pcm):
            for (index, row), (a, b) in zip(entries, positions):
                out = work / f"clip-{index}.mp3"
                encode(pcm, out, rate, channels, a, b)
                excerpts[row["target"]] = Excerpt(out, rate, a, b)
        pcm.unlink()
    return excerpts
