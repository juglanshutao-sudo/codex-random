"""Score 16 kHz mono PCM16 WAV; CSV goes to stdout."""
import argparse
import csv
import json
from pathlib import Path
import sys
import wave
import numpy as np

from experiment import predict, SPECS
from pitch import analyze, synth, FEATURES, WINDOW, HOP, RATE

BATCH_FRAMES = 128


def read_model(path):
    model = json.loads(path.read_text())
    if not isinstance(model, dict) or model.get("schema") != 1 or model.get("tracker") != "nccf-1024-160-v1":
        raise ValueError("unsupported model schema or tracker")
    if model.get("features") != list(FEATURES) or model.get("cols") != list(SPECS["odd"]):
        raise ValueError("feature schema mismatch")
    for name, size in (("weights", 7), ("mean", 6), ("scale", 6)):
        values = np.asarray(model.get(name), dtype=float)
        if values.shape != (size,) or not np.isfinite(values).all() or (name=="scale" and (values<=0).any()):
            raise ValueError(f"invalid model {name}")
    return model


def rows(path, model):
    with wave.open(str(path), "rb") as fh:
        if (fh.getframerate(), fh.getnchannels(), fh.getsampwidth()) != (RATE, 1, 2):
            raise ValueError("expected 16000 Hz mono PCM16 WAV")
        length = fh.getnframes()
        if length < WINDOW:
            raise ValueError("need at least 1024 samples (64 ms)")
        start = 0
        while start+WINDOW <= length:
            count = min(BATCH_FRAMES, 1 + (length-start-WINDOW)//HOP)
            need = WINDOW+(count-1)*HOP
            fh.setpos(start)
            data = fh.readframes(need)
            if len(data) != 2*need:
                raise ValueError("truncated WAV data")
            samples = np.frombuffer(data, dtype="<i2").astype(float)/32768
            t, f, X, valid = analyze(samples)
            p = predict(model, X)
            for ti, fi, pi, ok in zip(t, f, p, valid):
                yield [f"{start/RATE + ti:.3f}", f"{fi:.4f}" if ok else "",
                       f"{pi:.6f}" if ok else "", "scored" if ok else "silent"]
            start += count*HOP


def demo(path):
    samples = synth("inverse", 220, 20, -30, 0, master_seed=991)
    pcm = np.round(30000*samples/np.max(np.abs(samples))).astype("<i2")
    with path.open("xb") as raw, wave.open(raw, "wb") as fh:
        fh.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        fh.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(required=True, dest="cmd")
    d = sub.add_parser("demo", help="write the reproducible octave-error sample")
    d.add_argument("new_wav", type=Path)
    s = sub.add_parser("score", help="stream frame CSV")
    s.add_argument("wav", type=Path)
    s.add_argument("--model", type=Path, default=Path(__file__).parent/"evidence/main/model.json")
    args = ap.parse_args()
    try:
        if args.cmd == "demo":
            demo(args.new_wav)
        else:
            items = iter(rows(args.wav, read_model(args.model)))
            first = next(items)
            w = csv.writer(sys.stdout, lineterminator="\n")
            w.writerow(["end_sec", "estimate_hz", "octave_risk", "status"])
            w.writerow(first)
            w.writerows(items)
    except (OSError, ValueError, wave.Error, EOFError) as error:
        ap.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
