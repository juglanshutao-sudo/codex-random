"""Reproduce the two-day aperture comparison from the bundled Kepler cutout."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from astropy.io import fits

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from aperture_card import measure

DATA = PROJECT/"examples/kic8462852-q8.fits.gz"
TARGET = ("KIC 8462852", 4.6, 3.9, 2.2, 3.5, 5.0)


def evaluate():
    original_digest = hashlib.sha256(gzip.decompress(DATA.read_bytes())).hexdigest()
    if original_digest != "8aebdafcdb5b512519751ad6621452e04f45f4afa8fdb0513cf3c448c8539761":
        raise ValueError("bundled Kepler input differs from pinned source")
    options = SimpleNamespace(sigma=3., iterations=5, min_sky=8, pixels=False)
    cadences = []
    with fits.open(DATA) as hdus:
        light_curve = hdus[1].data
        pipeline_mask = (hdus[2].data & 2) != 0
        for frame in light_curve:
            record = dict(cadence=int(frame["CADENCENO"]), time_bkjd=float(frame["TIME"]),
                          quality=int(frame["QUALITY"]))
            if record["quality"] == 0:
                image = np.asarray(frame["FLUX"], dtype=float)
                card = measure(image, None, TARGET, options)
                # The optimal-aperture sum on the already corrected target-pixel
                # flux is a separately defined measurement of this same exposure.
                pipeline = float(np.sum(image[pipeline_mask]))
                assert card["net_flux"] is not None and np.isfinite(pipeline) and pipeline > 0
                record.update(circle_flux=card["net_flux"], optimal_sum=pipeline,
                              ratio=card["net_flux"]/pipeline, local_sky=card["sky_median"],
                              sky_count=card["sky_used"], flags="|".join(card["flags"]))
            cadences.append(record)
    used = [row for row in cadences if row["quality"] == 0]
    ratios = np.array([row["ratio"] for row in used])
    center = np.median(ratios)
    summary = dict(source_sha256=original_digest, target=TARGET[0], quarter=8,
                   coordinates_and_radii=list(TARGET[1:]), rows_total=len(cadences),
                   quality_zero=len(used), rejected_quality=len(cadences)-len(used),
                   first_used_bkjd=used[0]["time_bkjd"], last_used_bkjd=used[-1]["time_bkjd"],
                   median_circle_over_optimal=float(center),
                   ratio_relative_mad_ppm=float(1e6*np.median(np.abs(ratios-center))/center),
                   ratio_range=[float(ratios.min()),float(ratios.max())],
                   gradient_flags=sum("SKY_GRADIENT" in row["flags"] for row in used),
                   coverage_warnings=sum("SKY_DIRECTION_UNCONSTRAINED" in row["flags"] for row in used))
    return summary, cadences


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="write full cadence ledger; quality-rejected rows retain their flags")
    args = parser.parse_args()
    summary, rows = evaluate()
    if args.csv:
        fields = ["cadence","time_bkjd","quality","circle_flux","optimal_sum","ratio","local_sky","sky_count","flags"]
        with args.csv.open("w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(summary, indent=2))
