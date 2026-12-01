"""Run the fixed Seatfield protocol, export every seat and a matched audio demo."""
import argparse
import csv
import json
from pathlib import Path
import wave

import numpy as np
from seatfield import FS, REFLECTIONS, Room, fit, identity, score, locations


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.9g}" if isinstance(v, (float, np.floating)) else v
                             for k, v in row.items()})


def example(out, room, h, filters):
    t = np.arange(2 * FS) / FS
    chirp = np.sin(2*np.pi*(150*t + 650*t*t)) * np.minimum(1, t/.03) * np.minimum(1, (2-t)/.08)
    clips = [np.convolve(chirp, np.convolve(h, g)) for g in filters.values()]
    peak = max(np.max(abs(x)) for x in clips)
    for name, sound in zip(filters, clips):
        with wave.open(str(out / f"{name}.wav"), "wb") as wav:
            wav.setparams((1, 2, FS, 0, "NONE", "not compressed"))
            wav.writeframes(np.rint(sound * (0.7 * 32767 / peak)).astype("<i2").tobytes())
    (out / "example.json").write_text(json.dumps(dict(seed=100, reflection=.65,
        seat="ring-0.40/0", sample_rate=FS, pcm16_common_scale=0.7*32767/peak,
        size_m=room.size.tolist(), source_m=room.source.tolist(), centre_m=room.seat.tolist(),
        response=h.tolist(), filters={k: g.tolist() for k, g in filters.items()}), indent=1)+"\n")


def run(out):
    rows, pairs = [], []
    out.mkdir(exist_ok=True, parents=True)
    for seed in range(100, 124):
        room = Room.sample(seed)
        locs = list(locations(room))
        for refl in REFLECTIONS:
            hs = [room.response(pos, refl) for _, _, _, _, pos in locs]
            filters = dict(dry=identity(), single=fit(hs[:1]), multi=fit(hs[:5]))
            if seed == 100 and refl == .65:
                example(out, room, hs[13], filters)
            averages = {}
            for method, g in filters.items():
                errors = []
                peak_db = 20*np.log10(np.max(np.abs(np.fft.rfft(g, 4096))))
                for (group, idx, x, y, _), h in zip(locs, hs):
                    metrics = score(h, g)
                    if group.startswith("ring"):
                        errors.append(metrics["error"])
                    rows.append(dict(seed=seed, reflection=refl, method=method, group=group,
                                     position=idx, dx=x, dy=y, peak_db=peak_db, **metrics))
                averages[method] = np.mean(errors)
            pairs.append(dict(seed=seed, reflection=refl, **averages,
                              delta=averages["multi"]-averages["single"]))
    write_csv(out/"seats.csv", rows)
    write_csv(out/"rooms.csv", pairs)
    summary = []
    for refl in REFLECTIONS:
        cases = [row for row in pairs if row["reflection"] == refl]
        means = {k: float(np.mean([r[k] for r in cases])) for k in ("dry","single","multi")}
        decrease = 1 - means["multi"]/means["single"]
        improved = sum(int(r["delta"] < 0) for r in cases)
        summary.append(dict(reflection=refl, rooms=len(cases), **means,
                            reduction=decrease, improved=improved))
    (out/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory for research tables and WAV files")
    run(parser.parse_args().out)
