"""Validate the analytic reference against dense characteristic-matrix integration."""
import argparse
import math
from pathlib import Path

from fringe import accuracy_report, case_at, write_rows
from optics import Film, band_reference, summarize


def dense_admittance(film, bins):
    # Independent optical kernel: input admittance of the film on the substrate.
    def intensity(j):
        sigma = (1 + film.bandwidth * ((j + 0.5) / bins - 0.5)) / film.lambda0_nm
        beta = math.tau * film.n1 * film.thickness_nm * sigma
        c, s = math.cos(beta), math.sin(beta)
        admittance = (film.ns * c + 1j * film.n1 * s) / (c + 1j * film.ns * s / film.n1)
        return abs((film.n0 - admittance) / (film.n0 + admittance)) ** 2
    return math.fsum(intensity(j) for j in range(bins)) / bins


def extensions(out):
    # Off-grid geometries and sample counts chosen as mechanism checks after V1.
    cases = [
        ("review-4096-periods", 1, 2.4, 1.5, 32768, .25, 512),
        ("review-2048-periods", 1, 2.4, 1.5, 16384, .25, 1024),
        ("off-center-fraction", 1, 1.7, 1.46, 5.5, .075, 17),
        ("immersion", 1.33, 2.1, 1.52, 87.25, .073, 181),
        ("high-contrast", 1.22, 12.5, 1.37, 3000.75, .123, 61),
        ("zero-thickness", 1.2, .9, 1.88, 0, .875, 13),
        ("single-interface", 1.33, 1.33, 1.55, 160, .391, 19),
    ]
    rows = []
    for name, n0, n1, ns, m, b, samples in cases:
        f = Film(n0, n1, ns, m * 550 / (4 * n1), 550, b)
        result = summarize(f, samples)
        cross = accuracy_report(f, result)
        # Use independent, dense, coprime-looking node counts even at integer span.
        bins = 31 + max(32768, math.ceil(result["roundtrip_cycles_in_band"] * 64))
        coarse = dense_admittance(f, bins)
        fine_bins = 4 * bins + 1
        dense = dense_admittance(f, fine_bins)
        rows.append({"case": name, **vars(f), "samples": samples, "R_midpoint": result["R"],
                     "R_reference": cross["R"], "truncation_bound": cross["truncation_bound"],
                     "incoherent_gap_bound": cross["incoherent_gap_bound"],
                     "midpoint_status": cross["midpoint_status"], "coarse_bins": bins,
                     "R_coarse_matrix": coarse, "dense_bins": fine_bins,
                     "R_dense_matrix": dense, "dense_abs_difference": abs(dense - cross["R"])})
    out.mkdir(parents=True, exist_ok=True)
    write_rows(out / "held-out.csv", rows[0].keys(), (row.values() for row in rows))
    sweep = []
    for n1 in (math.sqrt(1.5), 1.38, 2.4):
        for m in (0, 1, 4, 8, 16, 64, 256):
            for b in (0, .02, .1, .25, .3125):
                f = case_at(n1, m, b)
                result = summarize(f, 1024)
                ref = band_reference(f)
                sweep.append([n1, m, b, result["R"], ref["R"], abs(result["R"] - ref["R"]),
                              ref["truncation_bound"], ref["incoherent_gap_bound"]])
    write_rows(out / "reference-grid.csv", ["n1", "quarter_wave_multiple", "bandwidth", "R_1024",
               "R_reference", "abs_difference", "truncation_bound", "incoherent_gap_bound"], sweep)
    print(f"Frozen grid size {len(sweep)}, max 1024-point difference {max(row[5] for row in sweep):.12g}")
    print(f"Held-out size {len(rows)}, max dense-matrix difference "
          f"{max(row['dense_abs_difference'] for row in rows):.12g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    extensions(parser.parse_args().out)
