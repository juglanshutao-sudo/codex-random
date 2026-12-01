"""Create playable original media for the meter example; requires FFmpeg with flite."""
import argparse
import array
import csv
from decimal import Decimal
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

HERE = Path(__file__).resolve().parent
RATE = 16000


def command(args):
    return subprocess.check_output(args)


def ff(*args):
    return command(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *map(str, args)])


def write_wav(path, samples):
    data = array.array("h", samples)
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(data.tobytes())


def make_source():
    samples = array.array("h", [0]) * (10*RATE)
    for start, end, text in [(0.5, 2.3, "Check the meter."), (2.5, 4.0, "Set the dial to three."),
                             (7.5, 9.5, "The needle is steady.")]:
        pcm = ff("-f", "lavfi", "-i", f"flite=text='{text}':voice=slt", "-ac", 1,
                 "-af", "atempo=1.25", "-ar", RATE, "-f", "s16le", "-")
        voice = array.array("h")
        voice.frombytes(pcm)
        if sys.byteorder == "big":
            voice.byteswap()
        left, right = int(start*RATE), int(end*RATE)
        # Ignore the synthesizer's trailing quiet padding beyond the subtitle.
        if any(abs(v) > 300 for v in voice[right-left:]):
            raise ValueError(f"voice exceeds authored cue: {text}")
        voice = voice[:right-left]
        samples[left:left+len(voice)] = voice
    for i in range(3*RATE):
        envelope = min(1, i/320, (3*RATE-1-i)/320)
        samples[4*RATE+i] = int(6000*envelope*math.sin(2*math.pi*440*i/RATE))
    return samples


def make_movie(wav, srt, movie):
    # Display the waveform and keep the actual text track independently selectable.
    with wave.open(str(wav)) as source:
        duration = str(Decimal(source.getnframes()) / source.getframerate())
    ff("-i", wav, "-i", srt, "-filter_complex",
       "[0:a]showwaves=s=320x120:rate=20:mode=line:colors=0x40bfbf,format=yuv420p[v]",
       "-map", "[v]", "-map", "0:a", "-map", "1:s", "-c:v", "libx264", "-preset", "ultrafast",
       "-r", "20", "-t", duration, "-crf", "24", "-c:a", "flac", "-c:s", "srt", "-disposition:s:0", "default", movie)


def render(destination):
    destination.mkdir()
    samples = make_source()
    result = destination/"export"
    command([sys.executable, str(HERE.parent/"caption_splice.py"), "export", str(HERE/"meter.srt"),
             str(HERE/"highlights.csv"), str(result), "--duration", "10"])
    edited = array.array("h")
    with (HERE/"highlights.csv").open(newline="") as f:
        for start, end, _ in csv.reader(f):
            if end:
                a = int(Decimal(start or "0")*RATE)
                b = int(Decimal(end)*RATE)
                edited.extend(samples[a:b])
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp)/"audio.wav"
        write_wav(wav, samples)
        make_movie(wav, HERE/"meter.srt", destination/"source.mkv")
        write_wav(wav, edited)
        movie = destination/"highlights.mkv"
        make_movie(wav, result/"edited.srt", movie)
    streams = json.loads(command(["ffprobe", "-v", "error", "-show_entries",
                                 "stream=codec_name,codec_type:format=duration", "-of", "json", str(movie)]))
    packets = json.loads(command(["ffprobe", "-v", "error", "-select_streams", "s", "-show_packets",
                                 "-show_entries", "packet=pts_time,duration_time", "-of", "json", str(movie)]))
    spans = []
    for packet in packets["packets"]:
        start = Decimal(packet["pts_time"])
        end = start + Decimal(packet["duration_time"])
        spans.append([int(start*1000), int(end*1000)])
    expected = [[500,2500],[3500,5300],[5500,6000],[6000,6750],[6750,7500],[7750,9750]]
    assert spans == expected, spans
    assert Decimal(streams["format"]["duration"]) == Decimal("9.75"), streams
    assert {s["codec_type"] for s in streams["streams"]} == {"video","audio","subtitle"}
    print(json.dumps({"samples_per_second": RATE, "source_samples": len(samples),
                      "edited_samples": len(edited), "ffprobe": streams, "decoded_caption_ms": spans}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    target = parser.parse_args().new_directory
    if target.exists() or target.is_symlink():
        parser.error(f"destination already exists: {target}")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp)/"movies"
        render(staged)
        staged.rename(target)
