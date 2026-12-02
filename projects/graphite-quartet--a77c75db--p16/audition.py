"""Five matched windows at original stereo gain, with a PCM comparison to the master."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from checks import measure
from render import PENCILS, RATE, ROOT, contact, load_score


def make_strip(media, out):
    work, groups = load_score(ROOT / "score")
    master = json.loads((media / "master.json").read_text())
    begin, end = 9.93, 11.37
    count = round((end - begin) * RATE)
    parts = []
    rows = []
    for v, pen in enumerate(PENCILS):
        clip = np.zeros((count,2))
        for e in groups["IV"]:
            a,b = max(e["start"],begin), min(e["start"]+e["dur"],end)
            if e["voice"] != v or b <= a:
                continue
            sig = contact(e["knots"],e["dur"],pen,master["seed"])
            n = round((b-a)*RATE)
            src = round((a-e["start"])*RATE)
            idx = round((a-begin)*RATE)
            clip[idx:idx+n] += sig[src:src+n]
        clip *= master["master_gain"]
        rows.append({"name":pen.name,"start_s":round(v*1.84,2),**measure(clip)})
        parts.append(clip)
    ensemble = sum(parts)
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(media/"graphite-quartet.flac"),
                                   "-f","s16le","pipe:1"])
    pcm = np.frombuffer(raw,dtype="<i2").reshape(-1,2)
    start = round((40+begin)*RATE)
    original = pcm[start:start+count]
    rebuilt = np.rint(ensemble*32767)
    err = int(np.abs(original.astype(float) - rebuilt).max())
    assert err <= 1, "window must reproduce the master (gain printed to seven decimals)"
    values = [r["rms"] for r in rows]
    spread = float(20*np.log10(max(values)/min(values)))
    assert spread < 9.0
    rows.append({"name":"tutti","start_s":7.36,**measure(original / 32767.)})
    # Use the true master excerpt in the last slot. Apply a 9 ms edge fade
    # consistently to all excerpt boundaries to avoid introducing edit clicks.
    parts.append(original / 32767.)
    edge = np.minimum(1,np.minimum(np.arange(count),np.arange(count)[::-1]) / (.009*RATE))
    blocks = []
    for i, clip in enumerate(parts):
        if i:
            blocks.append(np.zeros((round(.40*RATE),2)))
        blocks.append(clip * edge[:,None])
    data = np.rint(np.concatenate(blocks) * 32767).astype("<i2")
    out.mkdir(parents=True,exist_ok=True)
    subprocess.run(["ffmpeg","-v","error","-y","-f","s16le","-ar",str(RATE),"-ac","2",
                    "-i","pipe:0","-c:a","flac",str(out/"ear-map.flac")],input=data.tobytes(),check=True)
    report = {"source_from_s":49.93,"source_to_s":51.37,"duration_each_s":1.44,
              "gap_s":.40,"edge_fade_ms":9,"shared_gain":master["master_gain"],
              "rms_spread_db":round(spread,2),"max_sum_pcm_error":err,"windows":rows}
    (out/"ear-map.json").write_text(json.dumps(report,indent=2)+"\n")
    print(f"Matched solo/ensemble strip: {spread:.2f} dB spread, max PCM delta {err}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", type=Path, default=ROOT / "media")
    parser.add_argument("--out", type=Path, default=ROOT / "evidence")
    args = parser.parse_args()
    make_strip(args.media,args.out)
