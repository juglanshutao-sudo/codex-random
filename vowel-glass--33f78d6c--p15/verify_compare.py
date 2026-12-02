"""Round-trip the published A/B audition and check its source-frame and control alignment."""
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
A = ROOT / "examples/after-the-kiln.vgs"
B = ROOT / "examples/after-the-kiln-bright.vgs"


def call(script, *args, success=True):
    p = subprocess.run([sys.executable, "-B", ROOT/script, *args], capture_output=True, text=True)
    assert (p.returncode == 0) == success, p.stderr
    return p.stderr


def audio(path):
    with wave.open(str(path)) as w:
        assert (w.getframerate(), w.getsampwidth(), w.getnchannels()) == (24000, 2, 1)
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")


def table(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(tmp):
    out = tmp/"ab"
    call("compare.py", A, B, ".34", "1.32", out)
    for name in ("audition.wav", "cue.json", "comparison.csv"):
        assert (out/name).read_bytes() == (ROOT/"audition"/name).read_bytes()
    cue = json.loads((out/"cue.json").read_text())
    assert cue["a_score_sha256"] == hash_file(A) and cue["b_score_sha256"] == hash_file(B)
    assert (cue["source_first_frame"], cue["source_stop_frame"], cue["b_start_frame"]) == (8160,31680,30720)
    call("vowel_glass.py", B, tmp/"edited")
    clips = audio(out/"audition.wav")
    assert len(clips) == 54240 and np.all(clips[23520:30720] == 0)
    assert np.all(clips[[0,23519,30720,-1]] == 0)
    traces = []
    for offset, full in [(0, ROOT/"performance"), (30720,tmp/"edited")]:
        pcm = audio(full/"voice.wav")
        assert np.array_equal(clips[offset+120:offset+23520-120], pcm[8160+120:31680-120])
        traces.append({Decimal(r["seconds"]):r for r in table(full/"trace.csv")})
    both = table(out/"comparison.csv")
    for r in both:
        mark = Decimal(r["score_seconds"])
        for i, take in enumerate(("a","b")):
            src = traces[i][mark]
            for col,value in src.items():
                if col != "seconds":
                    assert r[f"{take}_{col}"] == value
        assert int(r["a_frame"]) == int(mark*24000) - 8160
        assert int(r["b_frame"]) == int(mark*24000) - 8160 + 30720
    focus = next(row for row in both if Decimal(row["score_seconds"]) == Decimal(".88"))
    assert (focus["a_f2_hz"],focus["b_f2_hz"]) == ("850.00000000","2270.00000000")
    assert focus["a_base_hz"] == focus["b_base_hz"]
    call("compare.py", A, A, ".340000001", ".40001", tmp/"control")
    control = json.loads((tmp/"control/cue.json").read_text())
    assert (control["source_first_frame"], control["source_stop_frame"]) == (8161, 9601)
    assert control["changed_samples"] == 0 and control["difference_rms"] == 0
    for start,end in (("0","0.005"),("0","9"),("1","0"),("nan","1")):
        call("compare.py",A,B,start,end,tmp/"failed",success=False)
        assert not (tmp/"failed").exists()
    assert "exists" in call("compare.py",A,B,"0","1",out,success=False)
    return {"file_sha256":hash_file(out/"audition.wav"), "frames":len(clips), "silent_gap_frames":7200,
            "source_matched_interior_frames_per_take":23280, "trace_rows_matched":len(both),
            "edited_samples":cue["changed_samples"], "difference_rms":cue["difference_rms"],
            "identical_score_changed_samples":control["changed_samples"], "source_at_0.88s":focus}


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        print(json.dumps(verify(Path(scratch)),indent=2))
