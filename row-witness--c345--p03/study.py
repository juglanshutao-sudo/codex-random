"""Reproduce all experimental evidence. Writes only to the supplied directory."""
import argparse
import csv
import hashlib
import io
import json
import platform
import statistics
import time
import zlib
from pathlib import Path

from PIL import Image, __version__ as PIL_VERSION

from corpus import SEEDS, STRATA, make_image
from rowwitness import NAMES, Trial, reconstruct


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check_decode(trial, modes, source):
    image = trial.file(modes)
    with Image.open(io.BytesIO(image)) as decoded:
        assert decoded.mode == "L" and decoded.size == (trial.width, trial.height)
        assert decoded.tobytes() == b"".join(source)
    raw = zlib.decompress(trial.compressed(modes))
    assert list(reconstruct(raw, trial.width, trial.height)) == source
    return image


def mode_string(modes):
    return "".join(map(str, modes))


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    trials, probes, certificates, timing = [], [], [], []
    strata_report = []
    max_loss = -1
    for kind in STRATA:
        losses, gains = [], []
        for seed in SEEDS:
            source = make_image(kind, seed)
            trial = Trial(source)
            clock = []
            for _ in range(3):
                start = time.perf_counter_ns()
                fixed, heuristic, initial, best, sizes, trace = trial.search()
                clock.append((time.perf_counter_ns()-start)/1e6)
            timing.append(dict(stratum=kind, seed=seed,
                               median_search_ms=round(statistics.median(clock), 4),
                               samples_ms="|".join(f"{v:.4f}" for v in clock)))
            for probe, (a, b, mode, size, improved) in enumerate(trace, 1):
                probes.append(dict(stratum=kind, seed=seed, probe=probe, start=a, stop=b,
                                   mode=mode, idat_bytes=size, accepted=int(improved)))
            loss = sizes[heuristic] - sizes[fixed]
            gain = sizes[initial] - sizes[best]
            losses.append(loss)
            gains.append(gain)
            strategies = [(name, (i,) * trial.height) for i, name in enumerate(NAMES)]
            strategies += [("heuristic", heuristic), ("fixed_best", fixed),
                           ("initial", initial), ("search", best)]
            for strategy, modes in strategies:
                image = check_decode(trial, modes, source)
                size = sizes[modes]
                zero = len(trial.compressed(modes, zero_tags=True))
                trials.append(dict(stratum=kind, seed=seed, width=trial.width, height=trial.height,
                                   source_sha256=hashlib.sha256(b"".join(source)).hexdigest(),
                                   strategy=strategy, modes=mode_string(modes), png_bytes=len(image),
                                   idat_bytes=size, bpp=round(len(image)*8/(trial.width*trial.height), 5),
                                   zero_tag_idat_bytes=zero, tag_delta=size-zero,
                                   extra_probes=len(trace) if strategy=="search" else 0))
            if loss > max_loss:
                max_loss = loss
                pgm = f"P5\n{trial.width} {trial.height}\n255\n".encode() + b"".join(source)
                (out/"example.pgm").write_bytes(pgm)
                (out/"example.png").write_bytes(trial.file(best))
                example = dict(stratum=kind, seed=seed, heuristic_png=len(trial.file(heuristic)),
                               fixed_png=len(trial.file(fixed)), search_png=len(trial.file(best)))
            if seed == SEEDS[0]:
                mini = [row[:12] for row in source[:4]]
                small = Trial(mini)
                optimal, score, nwin = small.exhaustive()
                _, h, _, s, _, _ = small.search()
                check_decode(small, optimal, mini)
                certificates.append(dict(stratum=kind, seed=seed, width=small.width, height=4,
                                         pixels_hex=b"".join(mini).hex(), evaluated=625,
                                         first_optimum=mode_string(optimal), num_optima=nwin,
                                         optimum_idat_bytes=score, heuristic_modes=mode_string(h),
                                         heuristic_gap=len(small.compressed(h))-score,
                                         search_modes=mode_string(s), search_gap=len(small.compressed(s))-score))
        strata_report.append(dict(stratum=kind, heuristic_loses=sum(v>0 for v in losses),
                                  heuristic_ties=losses.count(0), heuristic_wins=sum(v<0 for v in losses),
                                  heuristic_minus_fixed_bytes=sum(losses),
                                  improved_by_search=sum(v>0 for v in gains), search_bytes_saved=sum(gains)))
    for name, values in (("trials", trials), ("probes", probes), ("certificates", certificates),
                         ("timing", timing), ("strata", strata_report)):
        save_csv(out/f"{name}.csv", values)
    summary = dict(images=len(STRATA)*len(SEEDS), full_image_decodes=len(trials),
                   H1_layers=sum(row["heuristic_loses"]>0 for row in strata_report),
                   H2_layers=sum(row["improved_by_search"]>0 for row in strata_report),
                   exhaustive_assignments=len(certificates)*625, paired_histograms="exact",
                   example=example)
    for seed in SEEDS:
        for a,b in zip(make_image("repeated",seed),make_image("shuffled",seed),strict=True):
            assert sorted(a) == sorted(b)
    (out/"results.json").write_text(json.dumps(summary, indent=2)+"\n")
    (out/"versions.json").write_text(json.dumps(dict(python=platform.python_version(),
        zlib=zlib.ZLIB_RUNTIME_VERSION, pillow=PIL_VERSION, level=6),indent=2)+"\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    print(json.dumps(run(p.parse_args().output), ensure_ascii=False))
