"""Rebuild the original 'Porcelain rain' mono score, synthetic HRIRs and scene files."""
import json
from pathlib import Path
import wave

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE / "demo"
RATE = 22050


def save_wave(path, audio):
    x = np.asarray(audio)
    with wave.open(str(path), "wb") as f:
        f.setparams((1 if x.ndim == 1 else x.shape[1], 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(np.clip(np.rint(x*32768), -32768, 32767).astype("<i2").tobytes())


def save_json(name, doc):
    (ROOT/name).write_text(json.dumps(doc, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


def score():
    dry = np.zeros(RATE*6)
    rng = np.random.default_rng(73551)
    notes = [62, 69, 74, 76, 69, 67, 62, 65, 72, 69, 67, 62]
    for i, midi in enumerate(notes):
        onset = int((.12 + .44*i + .055*(i%2))*RATE)
        t = np.arange(min(int(RATE*.85), len(dry)-onset))/RATE
        freq = 440*2**((midi-69)/12)
        envelope = np.minimum(t*700, 1)
        tone = sum(a*np.exp(-t/tau)*np.sin(2*np.pi*ratio*freq*t)
                   for ratio, a, tau in [(1,.34,.26), (2.76,.11,.13), (4.09,.06,.09)])
        strike = rng.normal(0, .07, len(t))*np.exp(-t/.017)
        dry[onset:onset+len(t)] += envelope*(tone+strike)
    return dry


def response(deg):
    # Each ear has an onset delay, a three-tap shadow filter and a short reflection.
    side = np.sin(np.deg2rad(deg))
    rear = (1-np.cos(np.deg2rad(deg)))/2
    h = np.zeros((48, 2))
    for ear, sign in enumerate((-1, 1)):
        shadow = (1-sign*side)/2
        delay = int(np.rint(3 + 13*shadow))
        gain = .80-.33*shadow
        h[delay:delay+3, ear] = gain*np.array([1-.57*shadow, .39*shadow, .18*shadow])
        h[delay+6+int(np.rint(4*rear)), ear] -= .12+.06*rear
        h[delay+17, ear] += .06
    return h


def main():
    (ROOT/"ir").mkdir(parents=True, exist_ok=True)
    save_wave(ROOT/"dry.wav", score())
    entries = []
    for deg in range(0, 360, 45):
        h = response(deg)
        if deg in (90, 270):
            left, right = [f"ir/{deg:03}-{e}.wav" for e in ("L", "R")]
            save_wave(ROOT/left, h[:, 0])
            save_wave(ROOT/right, h[:, 1])
            entries.append(dict(deg=deg, left=left, right=right))
        else:
            name = f"ir/{deg:03}.wav"
            save_wave(ROOT/name, h)
            entries.append(dict(deg=deg, stereo=name))
    save_json("bank.json", dict(provenance="synthetic", credit="Azimuth Scene · original analytic demonstration, MIT", directions=entries))
    scenes = {"travel": [(0,270), (.65,270), (2.3,337), (2.7,359), (2.95,1), (4.3,55), (5.35,90)],
              "left": [(0,270)], "right": [(0,90)]}
    for name, track in scenes.items():
        save_json(name+".json", dict(title="Porcelain rain / "+name, source="dry.wav", bank="bank.json",
                                     keyframes=[dict(time=t, deg=a, gain=.88) for t,a in track]))


if __name__ == "__main__":
    main()
