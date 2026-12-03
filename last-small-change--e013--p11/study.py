"""《再点一次》. Nine controlled settings of the three-tap figure in the coda."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from compose import flac, project, resonance


RATE = 44100
CELL = round(2.0 * RATE)
BREAK = round(.65 * RATE)
# Vary the order, so the same material is never in the same position twice.
ORDER = ((1, 2, 0), (2, 0, 1), (0, 1, 2))
GESTURE = ((.12, .84, -.18), (.49, .47, -.13), (1.10, .64, -.04))


def voice(modes, coin):
    layer = np.zeros((CELL, 2), dtype=float)
    t = np.arange(round(.81 * RATE)) / RATE
    fade = np.minimum(1, (.81-t)/.032)
    for index, (time, gain, pan) in enumerate(GESTURE):
        # Fixed excitations and pan are identical for every object in this layer.
        modes_rng = np.random.default_rng(5200 + index)
        body = resonance(t, modes, modes_rng, .89 if index == 1 else 1.0)
        sound = body * np.minimum(1, t/.0006) * fade
        if coin:
            grain_t = t[:round(.0033 * RATE)]
            grain = np.random.default_rng(1100+index).standard_normal(len(grain_t))
            grain = np.diff(grain, prepend=0) * np.exp(-grain_t/.00053)
            sound[:len(grain)] += .10*grain*np.minimum(1,grain_t/.00014)
        project(layer, round(time*RATE), sound, pan, gain * (.80 if coin else .88))
    return np.rint(layer*23800).astype(np.int32)


def render(out):
    out.mkdir(parents=True, exist_ok=True)
    score = json.loads(Path("score.json").read_text())["scenes"]
    coins = [voice(scene["coin_modes"], True) for scene in score]
    surfaces = [voice(scene["table_modes"], False) for scene in score]
    rows = []
    cues = []
    for i, order in enumerate(ORDER):
        parts = []
        for j, surface in enumerate(order):
            cell = coins[i] + surfaces[surface]
            assert np.max(np.abs(cell)) < 32767
            parts.append(cell)
            cues.append([i+1, j+1, score[i]["coin"], score[surface]["table"],
                         3*i*CELL + i*BREAK + j*CELL, 3*i*CELL + i*BREAK + (j+1)*CELL])
        row = np.concatenate(parts)
        flac(out/f"row-{i+1}.flac", row, RATE)
        rows.append(row)
    rest = np.zeros((BREAK,2),dtype=np.int32)
    flac(out/"count-again.flac", np.concatenate([rows[0], rest, rows[1], rest, rows[2]]), RATE)
    with (out/"key.csv").open("w",newline="",encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["row","position","coin","surface","start_frame","end_frame_exclusive"])
        writer.writerows(cues)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("audio/study"))
    render(cli.parse_args().out)
