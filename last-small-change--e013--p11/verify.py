"""Independent tests of the released edition, using the decoded PCM and the event list."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np


RATE = 44100


def pcm(path):
    header = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
         "stream=sample_rate,channels", "-of", "json", str(path)]))["streams"][0]
    assert header == {"sample_rate":str(RATE), "channels":2}, (path, header)
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-"])
    return np.frombuffer(raw, "<i2").reshape(-1, 2).astype(np.int32)


def db(ratio):
    return round(float(20*np.log10(ratio)), 3)


def detect_contact(samples):
    audible = np.flatnonzero(np.abs(samples).max(axis=1) > 12)
    boundaries = np.flatnonzero(np.diff(audible) > round(.00045 * RATE)) + 1
    return audible[np.r_[0, boundaries]]


def audit(folder):
    whole = pcm(folder/"last-small-change.flac")
    stems = {v: pcm(folder/"stems"/(v+".flac")) for v in ("contact","resonance","friction")}
    assert all(v.shape == whole.shape for v in stems.values())
    assert np.array_equal(sum(stems.values()), whole)
    assert whole.shape == (2107980, 2)
    assert np.abs(whole).max() < 32767
    with (folder/"events.csv").open() as src:
        events = list(csv.DictReader(src))
    times = np.array([int(e["frame"]) for e in events])
    found = detect_contact(stems["contact"])
    assert len(found) == len(times) == 124
    frame_error = int(np.max(abs(times-found)))
    assert frame_error <= 8, frame_error
    scenes = []
    for scene, start, end in ((1,2.25,10.85),(2,14.50,25.60),(3,29.35,41.95)):
        indices = [i for i,e in enumerate(events) if int(e["scene"]) == scene and e["kind"] in ("rim","seat")]
        onsets = found[indices]
        assert abs(onsets[0]/RATE - start) < .0002 and abs(onsets[-1]/RATE - end) < .0002
        gaps = np.diff(onsets)
        assert np.all(np.diff(gaps) < 0)
        assert np.abs(stems["friction"][round(end*RATE):round((end+.6)*RATE)]).max() == 0
        section = whole[round(start*RATE):round(end*RATE)].astype(float)
        stereo_rms = np.sqrt(np.mean(section**2, axis=0))
        # Dominant resonator of the first isolated contact, independent of score parameters.
        first = stems["resonance"][onsets[0]:onsets[0]+4096].mean(axis=1) * np.hanning(4096)
        hz = np.argmax(abs(np.fft.rfft(first)))*RATE/4096
        scenes.append({"scene":scene, "rim_count":len(indices)-1, "observed_seat_s":round(onsets[-1]/RATE,6),
                       "first_gap_ms":round(gaps[0]*1000/RATE,3), "last_gap_ms":round(gaps[-1]*1000/RATE,3),
                       "left_minus_right_rms_db":db(stereo_rms[0]/stereo_rms[1]),
                       "first_ring_dominant_hz":round(hz,1)})
    windows = [(11.70,13.8),(26.4,28.8),(42.8,45.15),(47.0,47.8)]
    for a,b in windows:
        assert not np.any(whole[round(a*RATE):round(b*RATE)])
    first = found[[i for i,e in enumerate(events) if e["kind"]=="tap"][:3]]
    back = found[[i for i,e in enumerate(events) if e["kind"]=="return"]]
    assert len(back) == 3 and np.all(np.abs(np.diff(first)-np.diff(back)) <= 4)
    frames = whole.astype(float) / 32768
    window = RATE // 20
    rms = np.sqrt(np.mean(frames[:len(frames)//window*window].reshape(-1,window,2)**2, axis=(1,2)))
    active = rms[rms > .001]
    span = db(np.percentile(active,95) / np.percentile(active,5))
    assert span > 16
    return {"rate":RATE,"duration_s":len(whole)/RATE,"frames":len(whole),"channels":whole.shape[1],
            "mix_peak_dbfs":db(np.abs(frames).max()),"active_p95_minus_p05_rms_db":span,
            "active_window_ms":50,"window_threshold_dbfs":-60,"observed_attack_count":len(found),
            "max_detection_error_frames":frame_error,"stem_sum_error_lsb":0,"verified_silent_windows":windows,
            "pcm_sha256":hashlib.sha256(whole.astype("<i2").tobytes()).hexdigest(),"scenes":scenes}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", default="audio", type=Path)
    print(json.dumps(audit(cli.parse_args().folder), ensure_ascii=False, indent=2))
