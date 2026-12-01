"""Build an original 8-second station ident and fault fixtures; all audio is synthesized."""
import argparse
import array
import csv
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave


def ff(*args):
    return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-y", *map(str, args)],
                          check=True, capture_output=True, text=True)


def make(target):
    target.mkdir(parents=True, exist_ok=True)
    media = target / "media"
    media.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        rate = 24000
        melody = [60, 67, 64, 71, 69, 64, 62, 67, 60, 67, 64, 72, 69, 67, 62, 60]
        samples = array.array("h")
        for index in range(8 * rate):
            t = index / rate
            beat = int(t * 2)
            local = t - beat / 2
            hz = 440 * 2 ** ((melody[beat] - 69) / 12)
            env = min(1, local / 0.012) * math.exp(-7 * local) * min(1, (0.5 - local) / .04)
            samples.append(round(6000 * env * (math.sin(2 * math.pi * hz * local)
                                                + 0.14 * math.sin(2 * math.pi * 3 * hz * local))))
        if sys.byteorder == "big":
            samples.byteswap()
        bed = tmp / "bed.wav"
        with wave.open(str(bed), "wb") as f:
            f.setparams((1, 2, rate, 0, "NONE", ""))
            f.writeframes(samples.tobytes())
        speech = "You are listening to Harbor Radio. At dusk, the last ferry turns for home."
        dry = tmp / "mix.wav"
        ff("-i", bed, "-f", "lavfi", "-i", f"flite=text='{speech}':voice=slt",
           "-filter_complex", "[0:a]volume=0.37[b];[1:a]adelay=700[s];[b][s]amix=duration=first:normalize=0",
           "-ar", str(rate), dry)
        raw = ff("-i", dry, "-af", "loudnorm=print_format=json", "-f", "null", "-").stderr
        measured = float(json.loads(re.search(r'\{\s*"input_i".*?\}', raw, re.S).group())["input_i"])
        ff("-i", dry, "-i", bed, "-map", "0:a", "-map", "1:a", "-filter:a:0", f"volume={-23-measured:.3f}dB",
           "-filter:a:1", "volume=-16dB", "-metadata:s:a:0", "language=eng", "-metadata:s:a:1", "language=zxx",
           "-c:a", "flac", "-fflags", "+bitexact", "-flags:a", "+bitexact", media / "harbor-ident.mka")
        for name, src in (
            ("silence", "anullsrc=r=48000:cl=mono"),
            ("below-gate", "aevalsrc=0.0001*sin(2*PI*997*t):s=48000"),
            ("peak", "aevalsrc=if(between(t\\,2\\,2.002)\\,0.999*sin(2*PI*997*t)\\,0.1*sin(2*PI*997*t)):s=48000"),
        ):
            ff("-f", "lavfi", "-i", src, "-t", "4", "-c:a", "flac", media / f"{name}.flac")
    rows = [
        ("HARBOR", "2026-12-01", "English master", "media/harbor-ident.mka", 0, "eng", "broadcast"),
        ("HARBOR", "2026-12-01", "Music & effects", "media/harbor-ident.mka", 1, "zxx", "broadcast"),
        ("HARBOR", "2026-12-01", "Promised commentary", "media/harbor-ident.mka", 2, "", "broadcast"),
        ("CAL", "2026-12-01", "Digital zero", "media/silence.flac", 0, "", "broadcast"),
        ("CAL", "2026-12-01", "Below gate", "media/below-gate.flac", 0, "", "broadcast"),
        ("CAL", "2026-12-01", "Transient overshoot", "media/peak.flac", 0, "", "broadcast"),
        ("HARBOR", "2026-12-01", "Stereo playback", "media/harbor-ident.mka", 0, "eng", "dual-playback"),
    ]
    with (target / "delivery.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("programme", "date", "track", "file", "audio_index", "language", "profile"))
        w.writerows(rows)
    profiles = {"broadcast": {"target_lufs": -23, "tolerance_lu": 0.5, "max_dbtp": -1, "dual_mono": False},
                "dual-playback": {"target_lufs": -20, "tolerance_lu": 0.5, "max_dbtp": -1, "dual_mono": True}}
    (target / "profiles.json").write_text(json.dumps(profiles, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="a new or empty directory")
    dest = parser.parse_args().directory
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        parser.error("choose a new or empty directory")
    make(dest)
