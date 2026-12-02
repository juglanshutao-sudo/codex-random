"""Create the fictional pier field-log handoff using FFmpeg's BWF muxer."""
from pathlib import Path
import shutil
import subprocess
import sys


def write(path, ref, title, tone):
    path.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
               f"sine=frequency={tone}:sample_rate=8000:duration=0.125",
               "-bitexact", "-c:a", "pcm_s16le", "-write_bext", "1"]
    tags = {"description": title, "originator": "Field Audio Lab", "originator_reference": ref,
            "origination_date": "2026-11-29", "origination_time": "08:32:14",
            "time_reference": "246011200"}
    for k, v in tags.items():
        command.extend(["-metadata", f"{k}={v}"])
    subprocess.run([*command, str(path)], check=True)


def make(root):
    if root.exists() and any(root.iterdir()):
        raise SystemExit("Use an empty demo destination.")
    outgoing, incoming = root / "deposit", root / "delivery"
    files = [
        ("REEL-001", "bell", "Pier bell, first take", 330),
        ("REEL-002", "gate", "Loading gate", 410),
        ("REEL-003", "rope", "Mooring line", 280),
        ("REEL-004", "radio", "Harbour radio", 530),
        ("REEL-005", "horn", "Departing ferry", 160),
    ]
    for ref, name, title, tone in files:
        write(outgoing / (name + ".wav"), ref, title, tone)
    (incoming / "shelf-B").mkdir(parents=True)
    shutil.copyfile(outgoing / "bell.wav", incoming / "shelf-B" / "bell master.WAV")
    write(incoming / "gate.wav", "REEL-002", "Gate, catalog corrected", 410)
    write(incoming / "rope.wav", "REEL-003", "Mooring line", 285)
    shutil.copyfile(outgoing / "radio.wav", incoming / "radio.wav")
    shutil.copyfile(outgoing / "radio.wav", incoming / "radio copy.wav")
    write(incoming / "test.wav", "REEL-TEST", "Slate tone", 1000)


if __name__ == "__main__":
    make(Path(sys.argv[1]))
