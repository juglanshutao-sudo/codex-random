"""Reproduce a same-path redelivery and the localized stereo reconstruction check."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from test_trace import EX, make_stereo_fixture, run_qc


def read(work, name, output, expected, previous=None):
    run, path = run_qc(work, name, output, previous)
    if run.returncode != expected:
        raise RuntimeError(f"QC returned {run.returncode}: {run.stderr}")
    return path, json.loads(path.read_text())["rows"][0]


def held_peak_control():
    """Collect the same 2.2 s window from two FFmpeg metadata streams."""
    filters = {"held_amplitude": "ebur128=metadata=1:peak=true",
               "window_db": "aresample=192000:osf=dbl,asetpts=N/SR/TB,asetnsamples=n=19200:p=0,"
                            "astats=metadata=1:reset=1:measure_perchannel=Peak_level:measure_overall=none"}
    keys = {"held_amplitude": "lavfi.r128.true_peak", "window_db": "lavfi.astats.1.Peak_level"}
    result = {}
    for key, chain in filters.items():
        output = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(EX / "media/peak.flac"),
                                          "-af", chain + ",ametadata=print:file=-", "-f", "null", "-"], text=True)
        frames = re.split(r"(?=frame:\d+ )", output)
        frame = next(block for block in frames if re.search(r"pts_time:2\.2\s", block))
        result[key] = float(re.search(re.escape(keys[key]) + r"=(\S+)", frame)[1])
    assert result["held_amplitude"] > 0.99 and result["window_db"] < -18
    return {"window_start_s": 2.2, **result}


def experiment():
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        name = "delivery.mka"
        shutil.copyfile(EX / "media/harbor-ident.mka", work / name)
        base, first = read(work, name, "issued", 0)
        _, same = read(work, name, "repeat", 0, base)
        shutil.copyfile(EX / "media/peak.flac", work / name)
        _, changed = read(work, name, "redelivered", 1, base)
        make_stereo_fixture(work / "stereo.wav")
        _, stereo = read(work, "stereo.wav", "stereo-qc", 1)
        assert first["source_sha256"] == same["source_sha256"] == changed["previous_sha256"]
        assert changed["source_sha256"] != first["source_sha256"] and "SOURCE_REPLACED" in changed["issues"]
        spans = [(e["start_s"], e["end_s"], e["channels"]) for e in stereo["peak_trace"]["events"]]
        assert spans == [(0.3,0.4,[2]), (0.7,0.8,[2]), (1.0,1.037,[2])]
        return {"peak_hold_negative_control": held_peak_control(),
                "identity_experiment": {"same_manifest_path": name, "issued_sha256": first["source_sha256"],
                                       "repeat": same["source_comparison"], "redelivered_sha256": changed["source_sha256"],
                                       "redelivery_decision": changed["issues"]},
                "timing_experiment": {"generated_windows_s": [[0.34,0.36],[0.73,0.75],[1.01,1.03]],
                                      "channel_with_signal": 2, "duration_s": stereo["decoded_seconds"],
                                      "sample_peak_dbfs": float(stereo["raw"]["sample_peak_dbfs"]),
                                      "global_dbtp": stereo["true_peak_dbtp"], "peak_trace": stereo["peak_trace"]}}


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, allow_nan=False))
