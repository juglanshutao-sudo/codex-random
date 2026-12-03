"""Exercise the V1 review reproducer and failure recovery through the real CLI."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import wave
import xml.etree.ElementTree as ET

from export_files import LOCK_NAME, export_set

ROOT = Path(__file__).resolve().parent


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def exercise(tmp):
    tmp.mkdir(parents=True, exist_ok=True)
    wav = tmp / "take.wav"
    svg = tmp / "chart.svg"
    score = ROOT / "scores/postcard.json"
    cli = [sys.executable, str(ROOT / "intermezzo.py"), str(score), str(wav), "--chart"]
    wav.write_bytes(b"old take")
    chartdir = tmp / "chartdir"
    chartdir.mkdir()
    rejected = subprocess.run([*cli, str(chartdir)], capture_output=True)
    check(rejected.returncode == 2 and wav.read_bytes() == b"old take", "old recording lost")
    saved_size = wav.stat().st_size
    wav.unlink()
    rejected_new = subprocess.run([*cli, str(chartdir)], capture_output=True)
    check(rejected_new.returncode == 2 and not wav.exists(), "unexpected new take after error")
    subprocess.run([*cli, str(svg)], check=True, capture_output=True)
    with wave.open(str(wav), "rb") as stream:
        frames = stream.getnframes()
    chart_title = ET.parse(svg).getroot().tag
    check(frames == 193920 and chart_title.endswith("svg"), "incomplete new pair")
    wav.write_bytes(b"previous WAV")
    svg.write_text("previous chart")
    subprocess.run([*cli, str(svg)], check=True, capture_output=True)
    check(wav.read_bytes()[:4] == b"RIFF" and ET.parse(svg).getroot().tag == chart_title,
          "replacement pair failed")
    existing = wav.read_bytes()
    original_chart = svg.read_bytes()

    def reject_second(source, target):
        if Path(target) == svg and Path(source).name.startswith("new-"):
            raise OSError("simulated companion-device failure")
        return real_replace(source, target)

    real_replace = os.replace
    for old_pair in (True, False):
        if not old_pair:
            wav.unlink()
            svg.unlink()
        try:
            with patch("export_files.os.replace", side_effect=reject_second):
                with export_set({"wav": wav, "chart": svg}) as files:
                    files["wav"].write_bytes(b"new recording")
                    files["chart"].write_bytes(b"new chart")
        except OSError as exc:
            check("simulated" in str(exc), "incorrect rollback failure")
        else:
            raise AssertionError("injected publication failure was ignored")
        if old_pair:
            check(wav.read_bytes() == existing and svg.read_bytes() == original_chart,
                  "rollback did not preserve both previous files")
        else:
            check(not wav.exists() and not svg.exists(), "rollback leaked half of new take")

    # Another invocation cannot publish into this directory mid-transaction.
    with export_set({"test": wav}) as files:
        blocked = subprocess.run([*cli, str(svg)], capture_output=True)
        check(blocked.returncode == 2 and b"in use" in blocked.stderr, "concurrent write")
        files["test"].write_bytes(b"finished")
    check(not (tmp / LOCK_NAME).exists(), "staging directory leaked")
    # The ten-product release uses the same publication boundary as a single take.
    release = tmp / "release"
    release.mkdir()
    (release / "intermezzo.wav").write_bytes(b"old master")
    (release / "preparations.svg").mkdir()
    rejected_release = subprocess.run([sys.executable, str(ROOT / "make_demo.py"), str(release)],
                                      capture_output=True)
    check(rejected_release.returncode == 2, "invalid release companion accepted")
    check((release / "intermezzo.wav").read_bytes() == b"old master"
          and {f.name for f in release.iterdir()} == {"intermezzo.wav", "preparations.svg"},
          "failed release modified the output set")
    return {"directory_companion_exit": rejected.returncode,
            "previous_wav_bytes_after_failure": saved_size,
            "absent_wav_after_failure": "absent",
            "invalid_release_companion": "previous master intact; no new files",
            "successful_pair_wav_frames": frames,
            "successful_pair_svg_root": chart_title,
            "replacement_wav_sha256": hashlib.sha256(existing).hexdigest(),
            "publication_failure_existing_pair": "both restored",
            "publication_failure_new_pair": "both absent",
            "concurrent_export": "blocked until first export finished"}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        print(json.dumps(exercise(Path(directory)), indent=2))
