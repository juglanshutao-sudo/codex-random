"""Reconstruct the direct edit and the traveling knock with identical underlying scenes."""
import json
from pathlib import Path
import tempfile
import numpy as np
from render import ROOT, render_scene
from src.relay import join_scenes
from src.sound import RATE, edge_fade, flac, rms


def main():
    score = json.loads((ROOT / "score/letters.json").read_text())
    with tempfile.TemporaryDirectory(dir=ROOT/"evidence") as tmp:
        original = [render_scene(s,score["seed"]+100*i,Path(tmp))[0] for i,s in enumerate(score["scenes"])]
    joined = [x.copy() for x in original]
    join_scenes(joined,score["relays"],score["seed"])
    gain = .84/max(np.max(abs(x)) for x in joined)
    pause = np.zeros((round(.6*RATE),2))
    reel, report = [], []
    for i,relay in enumerate(score["relays"]):
        record = {"boundary":i+1,"order":["direct edit","traveling knock"],"window_ms":80}
        for stage,name in ((original,"direct_edit"),(joined,"traveling_knock")):
            window = np.concatenate([stage[i][-round(.04*RATE):],stage[i+1][:round(.04*RATE)]])
            record[name+"_rms_dbfs"] = round(float(20*np.log10(rms(window)*gain+1e-12)),3)
            excerpt = np.concatenate([stage[i][-round(1.36*RATE):],stage[i+1][:round(1.05*RATE)]])
            for ch in range(2):
                edge_fade(excerpt[:,ch],.028)
            reel.extend([excerpt*gain,pause])
        report.append(record)
    flac(ROOT/"evidence/handoff-before-after.flac", np.concatenate(reel))
    (ROOT/"evidence/handoff.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
