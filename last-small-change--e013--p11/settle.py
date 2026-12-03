"""Export or independently check same-level, stereo seat-point cross-sections."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from compose import flac
from verify import pcm, RATE


SOURCES = {
    "mix": "audio/last-small-change.flac",
    "contact": "audio/stems/contact.flac",
    "resonance": "audio/stems/resonance.flac",
    "friction": "audio/stems/friction.flac",
}
STOPS = (10.85, 25.60, 41.95)
BEFORE, AFTER, GAP = (round(RATE * seconds) for seconds in (1.20, .80, .55))
LENGTH = BEFORE + AFTER
BASE = Path("audio/settle")


def export():
    BASE.mkdir(exist_ok=True)
    bounds = []
    for scene, time in enumerate(STOPS, 1):
        seat = round(time*RATE)
        begin_at = (scene - 1)*(LENGTH+GAP)
        bounds.append((scene, seat-BEFORE, seat, seat+AFTER, begin_at, begin_at+BEFORE, begin_at+LENGTH))
    with (BASE/"cues.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("scene","source_start","source_seat","source_end_exclusive",
                         "reel_start","reel_seat","reel_end_exclusive"))
        writer.writerows(bounds)
    for name, source in SOURCES.items():
        raw = pcm(Path(source))
        reel = np.zeros((3*LENGTH+2*GAP, 2), dtype=np.int16)
        for _, start, _, end, dest, _, stop in bounds:
            reel[dest:stop] = raw[start:end]
        flac(BASE/(name+".flac"), reel, RATE)


def check():
    report = {}
    # These cues are expressed independently in seconds, including both gaps.
    slices = ((9.65, 0.0), (24.40, 2.55), (40.75, 5.10))
    for name, path in SOURCES.items():
        src = pcm(Path(path))
        out = pcm(BASE/(name+".flac"))
        assert out.shape == (313110, 2)
        tails = []
        for source_time, reel_time in slices:
            a, b = (round(time*RATE) for time in (source_time, reel_time))
            assert np.array_equal(src[a:a+2*RATE], out[b:b+2*RATE])
            post = out[b+round(1.2*RATE):b+2*RATE]
            active = np.flatnonzero(np.max(np.abs(post),axis=1) > 32768*.001)
            tails.append(round((int(active[-1])+1)*1000/RATE,2) if len(active) else 0)
        for a,b in ((2,2.55),(4.55,5.10)):
            assert np.max(np.abs(out[round(a*RATE):round(b*RATE)])) == 0
        report[name] = {"equal_stereo_frames":3*2*RATE, "gap_frames":2*round(.55*RATE),
                        "added_gain_db":0, "tail_above_minus60_dbfs_ms":tails}
    assert report["friction"]["tail_above_minus60_dbfs_ms"] == [0,0,0]
    a,b,c = report["resonance"]["tail_above_minus60_dbfs_ms"]
    assert 100 < a < 165 and 260 < b < 330 and 390 < c < 470
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("export","check"))
    if parser.parse_args().action == "export":
        export()
    else:
        print(json.dumps(check(), indent=2))
