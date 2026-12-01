"""Verify the shipped bank via an external decoder and recover/rebuild the recipe."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import table_reed as tr


def ffdecode(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-f", "f64le",
                                   "-acodec", "pcm_f64le", "-"])
    return np.frombuffer(raw, "<f8")


def main():
    bank = ROOT/"examples/estuary-bank"
    scan = ROOT/"examples/estuary-scan.wav"
    info, _ = tr.open_bank(bank)
    packed = ffdecode(bank/"packed.wav")
    stitched = np.concatenate([ffdecode(p) for p in sorted((bank/"frames").glob("*.wav"))])
    chapters = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "json", bank/"packed.wav"]))
    cue_offsets = [c["start"] for c in chapters["chapters"]]
    assert cue_offsets == list(range(0, 17*1024, 1024))
    audio = ffdecode(scan)
    with TemporaryDirectory() as work:
        regenerated = Path(work)/"rebuilt"
        tr.build(ROOT/"examples/recovered.json",regenerated)
        restored = ffdecode(regenerated/"packed.wav")
    # Independently predict the same sample/timbre path using the original sparse design.
    t = np.arange(len(audio))/48000
    pos = np.linspace(0,1,len(t))
    inputs = json.loads((ROOT/"examples/estuary.json").read_text())
    keys = inputs["keys"]
    anchors = np.array([k["at"] for k in keys])
    frames = np.array([sum(a*np.sin(2*np.pi*h*196*t+np.deg2rad(p)) for h,a,p in k["partials"])
                       for k in keys])
    left = np.searchsorted(anchors[1:-1],pos)
    alpha = (pos-anchors[left])/(anchors[left+1]-anchors[left])
    idx = np.arange(len(t))
    ideal = frames[left,idx]*(1-alpha) + frames[left+1,idx]*alpha
    delta = audio[480:-480]-ideal[480:-480]
    metrics = dict(ffprobe_cue_offsets=cue_offsets, frame_count=info["count"], samples_per_frame=info["size"],
                   packed_vs_frames_peak_error=float(np.max(abs(packed-stitched))),
                   imported_recipe_rebuild_peak_error=float(np.max(abs(packed-restored))),
                   scan_samples=int(len(audio)), scan_seconds=len(audio)/48000,
                   scan_peak=float(np.max(abs(audio))), scan_rms=float(np.sqrt(np.mean(audio**2))),
                   scan_vs_analytic_peak_error_omitting_fades=float(np.max(abs(delta))),
                   scan_wav_sha256=sha256(scan.read_bytes()).hexdigest(),
                   ffmpeg_version=subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0])
    print(json.dumps(metrics, indent=2))
    assert metrics["packed_vs_frames_peak_error"] == 0 and len(packed) == 17*1024
    assert metrics["imported_recipe_rebuild_peak_error"] < 3/tr.PCM
    assert metrics["scan_samples"] == 192000 and metrics["scan_peak"] < 1
    assert metrics["scan_vs_analytic_peak_error_omitting_fades"] < 2e-7


if __name__ == "__main__":
    main()
