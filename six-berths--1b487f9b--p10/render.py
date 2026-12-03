"""Render the fixed score into two phase- and gain-matched performances."""
from pathlib import Path
import argparse
import csv
import json
import re
import wave

import numpy as np

ROOT = Path(__file__).resolve().parent
RATE = 32000
STEP = 0.4
TONES = ["D3", "A3", "C4", "E4", "G4", "D5"]
HZ = 440 * 2 ** ((np.array([50, 57, 60, 64, 67, 74]) - 69) / 12)
N = 150 * round(RATE * STEP)
NAMES = ["开港", "换班", "落闸"]
CUES = ["低音抛出一根长缆，让高处的回答越过它。", "两只手轮值，一只留下音头，一只接走尾声。", "闸门逐道合上，最后只剩最低的一片钢。"]
ACTIONS = {"hit":"敲", "press":"压", "lift":"释"}


def read_score(path):
    rows = [s.split() for s in path.read_text().splitlines() if s.strip() and not s.startswith("#")]
    if len(rows) != 36:
        raise ValueError("需要十八小节，每小节两行")
    events = []
    for row, (hand, *tokens) in enumerate(rows):
        if hand != "LR"[row % 2] or len(tokens) != 8:
            raise ValueError(f"第 {row+1} 行手别或时值有误")
        for slot, token in enumerate(tokens):
            if token == ".":
                continue
            match = re.fullmatch(r"([xo]?)([1-6])([>~]?)", token)
            if not match or (match[1] and match[3]):
                raise ValueError(f"无效动作 {token}")
            tick = row // 2 * 8 + slot
            act = {"x":"press", "o":"lift", "":"hit"}[match[1]]
            events.append(dict(tick=tick, sec=round(tick * STEP, 3), hand=hand,
                               action=act, tongue=int(match[2]), velocity={"":.73, ">":.96, "~":.46}[match[3]] if act=="hit" else 0))
    events.sort(key=lambda e:(e["tick"], ["lift","press","hit"].index(e["action"])))
    held, sounded = {}, set()
    for e in events:
        hand, t, a = e["hand"], e["tongue"], e["action"]
        if a == "lift":
            if held.pop(hand, None) != t:
                raise ValueError(f"释放未持音舌 {e}")
        elif hand in held or t in held.values():
            raise ValueError(f"手部或音舌占用 {e}")
        elif a == "press":
            if t not in sounded:
                raise ValueError(f"制音前未敲 {e}")
            held[hand] = t
        else:
            sounded.add(t)
    if held:
        raise ValueError(f"尚未松手 {held}")
    return events


def render(events, active):
    mix = np.zeros((N, 2))
    samples = round(RATE * STEP)
    for idx, f in enumerate(HZ):
        own = [e for e in events if e["tongue"] == idx+1]
        contact = np.zeros(N, dtype='float32')
        for e in own:
            at = e["tick"] * samples
            if e["action"] == "press":
                down = at
            if e["action"] == "lift" and active:
                contact[down:at] = 1.
        integral = np.cumsum(contact, dtype=float) / RATE
        voice = np.zeros(N)
        shell = np.zeros(N)
        for e in own:
            if e["action"] != "hit":
                continue
            at = e["tick"] * samples
            end = min(N, at + 12 * RATE)
            t = np.arange(end-at) / RATE
            damp = integral[at:end] - integral[at]
            vel = e["velocity"]
            note = np.zeros_like(t)
            # Off-harmonic overtone pair breathes against the fundamental.
            for ratio, gain, tau, loss in [(1,.78,1.55,17),(2.008,.24,.89,21),
                                            (2.98,.08,.38,26),(4.11,.055,.20,28),
                                            (1.004,.16,1.02,17)]:
                note += gain * np.exp(-t / (tau*(1-.045*idx)) - loss*damp) * np.sin(2*np.pi*f*ratio*t)
            attack = -np.expm1(-t/.004)
            voice[at:end] += vel * attack * note
            # A quieter shell resonance survives tongue contact.
            shell[at:end] += .067*vel*attack*np.exp(-t/.31)*np.sin(2*np.pi*112*t)
        pan = [.32,.62,.23,.76,.42,.65][idx]
        mix += voice[:,None] * np.array([np.cos(pan*np.pi/2), np.sin(pan*np.pi/2)])
        mix += shell[:,None] * .707
    dry = mix.copy()
    for lag, gains in [(.031,(.082,.048)),(.057,(.041,.073)),(.093,(.031,.034))]:
        k = round(lag*RATE)
        mix[k:] += dry[:-k,::-1] * gains
    # A common 160 ms mastering fade ends both recordings at a zero crossing.
    k = round(.16 * RATE)
    mix[-k:] *= np.cos(np.linspace(0, np.pi/2, k))[:,None]**2
    return mix


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT/"album")
    p.add_argument("--score", type=Path, default=ROOT/"music/score.txt")
    a = p.parse_args()
    ev = read_score(a.score)
    a.out.mkdir(parents=True, exist_ok=True)
    main_mix, open_mix = render(ev, True), render(ev, False)
    gain = .83 / max(np.abs(main_mix).max(), np.abs(open_mix).max())
    for name, mix in [("six-berths",main_mix),("open-tongues",open_mix)]:
        pcm = np.rint(mix*gain*32767).astype("<i2")
        with wave.open(str(a.out/(name+".wav")), "wb") as w:
            w.setparams((2,2,RATE,0,"NONE","not compressed"))
            w.writeframes(pcm.tobytes())
        print(name, "peak", int(np.abs(pcm).max()), "rms", round(np.sqrt(np.mean((mix*gain)**2)),5))
    with (a.out/"events.csv").open("w",newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=ev[0].keys())
        w.writeheader()
        w.writerows(ev)
    with (a.out/"work.js").open("w") as fp:
        fp.write("window.album="+json.dumps(dict(events=ev,tones=TONES,names=NAMES,cues=CUES),ensure_ascii=False)+";\n")
    from measure import measure
    measure(a.out)
    import print_score
    print_score.make(ev, a.out/"score.html")
    print(len(ev), "events;", N/RATE, "seconds per track")


if __name__ == "__main__":
    main()
