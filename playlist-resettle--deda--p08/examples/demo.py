"""Build a tiny synthetic library and use only the public command-line interface."""
from pathlib import Path
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

HERE = Path(__file__).resolve().parent
CLI = HERE.parent / "resettle.py"


def run(*args, failure=False):
    proc = subprocess.run([sys.executable, str(CLI), *map(str, args)], capture_output=True, text=True)
    print("$", args[0], "\n" + (proc.stderr or proc.stdout).strip())
    assert (proc.returncode != 0) == failure


def demo(base):
    root = base / "library"
    for i, name in enumerate(["现场/晨雾.wav", "Studio/Blue Hour.wav", "现场/合奏.wav", "Studio/合奏.wav"]):
        file = root / name
        file.parent.mkdir(exist_ok=True, parents=True)
        with wave.open(str(file), "wb") as wav:
            wav.setparams((1, 2, 8000, 0, "NONE", ""))
            wav.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(t * (i + 1) * 0.1)))
                                     for t in range(8000)))
    plan, decided = base / "scan.json", base / "decision.json"
    output = root / "旅途.m3u8"
    run("scan", HERE / "old.m3u8", root, plan, "--old-root", r"M:\Music")
    run("export", plan, root, output, failure=True)
    assert not output.exists()
    run("choose", plan, 6, "现场/合奏.wav", decided)
    run("export", decided, root, output)
    moved = root.rename(base / "搬动后")
    run("verify", moved / output.name, moved)
    text = (moved / output.name).read_text(encoding="utf8")
    expected = ["./现场/晨雾.wav", "./Studio/Blue Hour.wav", "./现场/合奏.wav", "./现场/晨雾.wav"]
    assert [x for x in text.splitlines() if x.startswith("./")] == expected
    assert text.count("#EXTINF") == 2 and text.endswith("https://example.invalid/live\n")
    for path in expected:
        with wave.open(str(moved / path)) as wav:
            assert len(wav.readframes(wav.getnframes())) == 16000
    run("export", decided, moved, moved / output.name, failure=True)
    (moved / "现场/合奏.wav").unlink()
    run("export", decided, moved, moved / "stale.m3u8", failure=True)
    print("PASS: duplicate occurrence, metadata, decoded PCM, move/reopen, no overwrite, stale plan")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        demo(Path(tmp))
