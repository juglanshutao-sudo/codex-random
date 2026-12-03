"""Audit an indexed single-line silicon peak list (flat Bragg–Brentano)."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from dataclasses import dataclass
from xml.sax.saxutils import escape


def number(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number")
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number") from None
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return value


def configure(raw):
    if not isinstance(raw, dict):
        raise ValueError("configuration must be a JSON object")
    for field in ("sample", "line"):
        if not isinstance(raw.get(field), str) or not raw[field].strip():
            raise ValueError(f"missing {field}")
    if raw.get("spectrum") != "single-line":
        raise ValueError("a resolved single-line peak list is required")
    if raw.get("geometry") != "flat-plate-bragg-brentano":
        raise ValueError("geometry must be flat-plate-bragg-brentano")
    if raw.get("positive_height") not in ("below-axis", "above-axis"):
        raise ValueError("positive_height must be below-axis or above-axis")
    cfg = raw.copy()
    for field in ("lattice_nm", "wavelength_nm", "radius_mm", "reference_temperature_c", "specimen_temperature_c"):
        cfg[field] = number(cfg.get(field), field)
    if min(cfg[k] for k in ("lattice_nm", "wavelength_nm", "radius_mm")) <= 0:
        raise ValueError("lattice, wavelength and radius must be positive")
    delta_t = cfg["specimen_temperature_c"] - cfg["reference_temperature_c"]
    if delta_t and "alpha_per_c" not in cfg:
        raise ValueError("different temperatures require the linear expansion coefficient alpha_per_c")
    alpha = number(cfg.get("alpha_per_c", 0), "alpha_per_c")
    cfg["lattice_at_specimen_nm"] = number(cfg["lattice_nm"] * (1 + delta_t * alpha), "temperature-adjusted lattice")
    if cfg["lattice_at_specimen_nm"] <= 0:
        raise ValueError("temperature-adjusted lattice must be positive")
    return cfg


@dataclass(frozen=True)
class Peak:
    id: str
    hkl: tuple
    observed: float
    sigma: float
    reference: float
    x: float  # cos(reference theta)

    @property
    def shift(self):
        return self.observed - self.reference


def bragg(cfg, hkl):
    # Diamond cubic selection rule: all odd, or all even with sum divisible by four.
    all_odd = all(i % 2 for i in hkl)
    even_allowed = all(i % 2 == 0 for i in hkl) and sum(hkl) % 4 == 0
    if not any(hkl) or not (all_odd or even_allowed):
        raise ValueError(f"forbidden silicon reflection {hkl}")
    sine = cfg["wavelength_nm"] / (2 * cfg["lattice_at_specimen_nm"]) * math.hypot(*hkl)
    if not 0 < sine < 1:
        raise ValueError(f"{hkl} is outside the open 0–180 degree Bragg range")
    theta = math.asin(sine)
    return math.degrees(2 * theta), math.cos(theta)


@dataclass(frozen=True)
class Candidate:
    id: str
    hkl: tuple
    sigma: float
    reference: float
    x: float


def read_peaks(path, cfg, *, minimum=2, survey=False):
    peaks = []
    ids = set()
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        needed = {"id", "h", "k", "l", "sigma_deg"}
        if not survey:
            needed.add("observed_2theta_deg")
        if not needed <= set(reader.fieldnames or ()) or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"require uniquely named columns including {', '.join(sorted(needed))}")
        for row in reader:
            try:
                if None in row or any(row[k] is None for k in needed):
                    raise ValueError("column count does not match the header")
                label = row["id"].strip()
                if not label or label in ids:
                    raise ValueError("peak id must be nonempty and unique")
                ids.add(label)
                hkl = tuple(int(row[k]) for k in "hkl")
                ref, x = bragg(cfg, hkl)
                sigma = number(row["sigma_deg"], "sigma")
                if sigma <= 0:
                    raise ValueError("require sigma > 0")
                if survey:
                    peaks.append(Candidate(label, hkl, sigma, ref, x))
                else:
                    observed = number(row["observed_2theta_deg"], "observed 2theta")
                    if not 0 < observed < 180:
                        raise ValueError("require 0 < observed 2theta < 180")
                    peaks.append(Peak(label, hkl, observed, sigma, ref, x))
            except (ValueError, OverflowError) as e:
                raise ValueError(f"CSV line {reader.line_num}: {e}") from None
    if len(peaks) < minimum:
        raise ValueError(f"need at least {minimum} peak(s)")
    return peaks


def design(peaks):
    # No observed angle is used to forecast the precision of a proposed scan.
    scale = min(p.sigma for p in peaks)
    weights = [(scale / p.sigma) ** 2 for p in peaks]
    total = math.fsum(weights)
    xbar = math.fsum(w * p.x for w, p in zip(weights, peaks)) / total
    sxx = math.fsum(w * (p.x - xbar) ** 2 for w, p in zip(weights, peaks))
    if sxx / total <= (8 * sys.float_info.epsilon) ** 2:
        return None
    slope_se = scale / math.sqrt(sxx)
    mean_se = scale / math.sqrt(total)
    intercept_se = math.hypot(mean_se, xbar * slope_se)
    rms_x = math.hypot(xbar, math.sqrt(sxx / total))
    return dict(z_se=intercept_se, b_se=slope_se, mean_se=mean_se, xbar=xbar,
                weights=weights, total=total, sxx=sxx, r=xbar/rms_x,
                condition=(rms_x+xbar)/math.sqrt(sxx/total))


def solve(peaks):
    fit = design(peaks)
    if fit is None:
        return None
    ybar = math.fsum(w * p.shift for w, p in zip(fit["weights"], peaks)) / fit["total"]
    sxy = math.fsum(w * (p.x-fit["xbar"]) * (p.shift-ybar) for w,p in zip(fit["weights"],peaks))
    fit["b"] = sxy / fit["sxx"]
    fit["z"] = ybar - fit["b"] * fit["xbar"]
    return fit


def forecast(fit, x, sigma):
    predicted_shift = fit["z"] + fit["b"] * x
    mean_se = math.hypot(fit["mean_se"], fit["b_se"] * (x-fit["xbar"]))
    return predicted_shift, mean_se, math.hypot(sigma, mean_se)


def plan_survey(peaks, candidates, factor):
    projections = []
    for candidate in candidates:
        augmented = peaks + [candidate]
        fit = design(augmented)
        # A distinct observation at the same hkl may be proposed deliberately.
        untestable = [p.id for i,p in enumerate(augmented) if design(augmented[:i]+augmented[i+1:]) is None]
        projections.append(dict(id=candidate.id, hkl=candidate.hkl,
                                bragg_2theta_deg=candidate.reference, proposed_sigma_deg=candidate.sigma,
                                zero_se_deg=fit["z_se"] if fit else None,
                                height_se_mm=fit["b_se"]/abs(factor) if fit else None,
                                condition=fit["condition"] if fit else None,
                                untestable_after=untestable))
    return projections


def audit(cfg, peaks, checks=(), candidates=()):
    ids = [p.id for p in (*peaks, *checks, *candidates)]
    if len(set(ids)) != len(ids) and (checks or candidates):
        raise ValueError("use distinct row ids across calibration, held-out and proposed peaks")
    factor = math.degrees(2 / cfg["radius_mm"])
    if cfg["positive_height"] == "below-axis":
        factor = -factor
    min_sigma = min(p.sigma for p in peaks)
    weights = [(min_sigma / p.sigma) ** 2 for p in peaks]
    zero_only = math.fsum(w * p.shift for w, p in zip(weights, peaks)) / math.fsum(weights)
    report = dict(configuration=cfg, n_peaks=len(peaks), angle_range_deg=[min(p.reference for p in peaks), max(p.reference for p in peaks)],
                  zero_only=dict(zero_deg=zero_only, chi2=sum(((p.shift-zero_only)/p.sigma)**2 for p in peaks)))
    fit = solve(peaks)
    report["status"] = "rank-deficient" if fit is None else ("weak-separation" if abs(fit["r"]) >= .995 else "resolved-design")
    report["joint"] = None
    report["suspect_ids"] = []
    rows = []
    for i, p in enumerate(peaks):
        row = dict(id=p.id, h=p.hkl[0], k=p.hkl[1], l=p.hkl[2], observed_2theta_deg=p.observed,
                   sigma_deg=p.sigma, bragg_2theta_deg=p.reference, observed_minus_bragg_deg=p.shift,
                   fitted_shift_deg=None, corrected_2theta_deg=None, residual_deg=None, leverage=None,
                   standardized_residual=None, loo_zero_deg=None, loo_height_mm=None, loo_delta_zero_deg=None,
                   loo_delta_height_mm=None, height_se_without_mm=None, loo_state="undefined", diagnostic_reason="full-design-rank-deficient")
        if fit:
            pred = fit["z"] + fit["b"] * p.x
            residual = p.shift - pred
            leverage = min(1.0, fit["weights"][i] * (1/fit["total"] + (p.x-fit["xbar"])**2 / fit["sxx"]))
            row.update(fitted_shift_deg=pred, corrected_2theta_deg=p.observed-pred, residual_deg=residual, leverage=leverage)
            kept = peaks[:i] + peaks[i+1:]
            other = solve(kept) if len(kept) >= 2 else None
            row["diagnostic_reason"] = ("too-few-remaining-peaks" if len(kept) < 2
                                        else "remaining-design-rank-deficient")
            if other:
                row["diagnostic_reason"] = None
                row.update(height_se_without_mm=other["b_se"]/abs(factor), loo_zero_deg=other["z"], loo_height_mm=other["b"]/factor,
                           loo_delta_zero_deg=other["z"]-fit["z"], loo_delta_height_mm=(other["b"]-fit["b"])/factor,
                           loo_state="weak-separation" if other["r"] >= .995 else "resolved-design")
                # Predict independently held-out point; this equals e/[sigma*sqrt(1-h)].
                predicted, _, predictive_se = forecast(other, p.x, p.sigma)
                row["standardized_residual"] = (p.shift - predicted) / predictive_se
                if abs(row["standardized_residual"]) >= 3:
                    report["suspect_ids"].append(p.id)
        rows.append(row)
    unchecked = [{"id": row["id"], "reason": row["diagnostic_reason"]} for row in rows if row["diagnostic_reason"]]
    report["loo_coverage"] = dict(tested=len(rows)-len(unchecked), total=len(rows), untested=unchecked)
    if fit:
        chi2 = sum((row["residual_deg"]/row["sigma_deg"])**2 for row in rows)
        dof = len(peaks)-2
        report["joint"] = dict(zero_deg=fit["z"], height_mm=fit["b"]/factor,
                               zero_se_deg=fit["z_se"], height_se_mm=fit["b_se"]/abs(factor),
                               correlation_zero_height=-math.copysign(fit["r"],factor),
                               normalized_condition=fit["condition"], dof=dof, chi2=chi2,
                               reduced_chi2=chi2/dof if dof else None)
    if candidates:
        report["prospective_scan"] = plan_survey(peaks, candidates, factor)
    if checks:
        check_rows = []
        for peak in checks:
            result = dict(id=peak.id, hkl=peak.hkl, reference_deg=peak.reference,
                          observed_deg=peak.observed, sigma_deg=peak.sigma, predicted_deg=None,
                          prediction_se_deg=None, discrepancy_deg=None, standardized_discrepancy=None)
            if fit:
                predicted_shift, _, se = forecast(fit, peak.x, peak.sigma)
                discrepancy = peak.shift - predicted_shift
                result.update(predicted_deg=peak.reference+predicted_shift, prediction_se_deg=se,
                              discrepancy_deg=discrepancy, standardized_discrepancy=discrepancy/se)
            check_rows.append(result)
        report["held_out"] = {"status": "checked" if fit else "training-rank-deficient", "peaks":check_rows}
    return report, rows


def residual_plot(rows, report):
    plotted = [r for r in rows if r["residual_deg"] is not None]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 350" width="760" height="350" role="img" aria-labelledby="title desc">',
           '<title id="title">Silicon peak residuals</title><desc id="desc">Observed minus joint fitted angle with input one-sigma error bars.</desc>',
           '<rect width="760" height="350" fill="#fafaf6"/><g font-family="sans-serif" fill="#22312c">',
           '<text x="64" y="31" font-weight="bold" font-size="20">Peak residuals after joint correction</text>',
           '<text x="64" y="54" font-size="13">Observed − fitted 2θ (degrees) · bars show supplied peak-center σ</text>']
    coverage = report["loo_coverage"]
    svg.append(f'<text x="64" y="73" font-size="12">Leave-one-out tested {coverage["tested"]}/{coverage["total"]} · circle tested · cross untested · red circle flagged</text>')
    if plotted:
        lo, hi = report["angle_range_deg"]
        bound = max(abs(r["residual_deg"]) + r["sigma_deg"] for r in plotted) * 1.14
        def x(v):
            return 90 + (v-lo)/(hi-lo)*600
        def y(v):
            return 180 - 93*v/bound
        for v in (-bound, -bound/2, 0, bound/2, bound):
            svg.append(f'<path d="M80 {y(v):.2f}H710" stroke="{"#324f42" if v==0 else "#d4d9d5"}"/><text x="74" y="{y(v)+4:.2f}" text-anchor="end" font-size="11">{v:.3g}</text>')
        for j in range(5):
            v = lo + j*(hi-lo)/4
            svg.append(f'<text x="{x(v):.2f}" y="294" text-anchor="middle" font-size="12">{v:.1f}°</text>')
        for r in plotted:
            xx, yy = x(r["bragg_2theta_deg"]), y(r["residual_deg"])
            col = "#bb422d" if r["id"] in report["suspect_ids"] else "#16685e"
            sigma = r["sigma_deg"]
            point = f'<circle cx="{xx:.2f}" cy="{yy:.2f}" r="4" fill="{col}"/>'
            reason = r["diagnostic_reason"]
            if reason:
                col = "#6d526d"
                point = f'<path d="M{xx-5:.2f} {yy-5:.2f}l10 10m-10 0l10 -10" fill="none" stroke="{col}" stroke-width="2"/>'
            svg.append(f'<g><title>{escape(r["id"])} · {reason or "tested"} · residual {r["residual_deg"]:.6g}°</title><path d="M{xx:.2f} {y(r["residual_deg"]-sigma):.2f}V{y(r["residual_deg"]+sigma):.2f}" stroke="{col}"/>{point}</g>')
        svg.append('<text x="390" y="326" text-anchor="middle" font-size="14">Reference Bragg angle 2θ</text>')
    else:
        svg.append('<text x="64" y="160" font-size="16">A unique joint fit needs distinct reference angles.</text>')
    return "\n".join(svg+['</g></svg>'])+"\n"


def export(out, report, rows):
    if out.exists():
        raise ValueError(f"output directory already exists: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as scratch:
        stage = Path(scratch)/"report"
        stage.mkdir()
        (stage/"report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")
        with (stage/"peaks.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (stage/"residuals.svg").write_text(residual_plot(rows, report), encoding="utf-8")
        os.rename(stage, out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="instrument and reference JSON")
    parser.add_argument("peaks", type=Path, help="indexed peak CSV")
    parser.add_argument("--out", type=Path, required=True, help="new directory for JSON, CSV and residuals.svg")
    parser.add_argument("--check-peaks", type=Path, help="held-out observed peaks from the same mount, assessed without refitting")
    parser.add_argument("--survey", type=Path, help="candidate reflections with expected one-sigma precision (no observed angles needed)")
    args = parser.parse_args(argv)
    try:
        cfg = configure(json.loads(args.config.read_text(encoding="utf-8-sig")))
        peaks = read_peaks(args.peaks, cfg)
        checks = read_peaks(args.check_peaks, cfg, minimum=1) if args.check_peaks else []
        candidates = read_peaks(args.survey, cfg, minimum=1, survey=True) if args.survey else []
        report, rows = audit(cfg, peaks, checks, candidates)
        export(args.out, report, rows)
    except (ValueError, OSError, ArithmeticError, csv.Error) as e:
        parser.exit(2, f"silicon-zero: {e}\n")
    print(f'{report["status"]}, {report["n_peaks"]} peaks; output {args.out}')
    if report["joint"]:
        fit = report["joint"]
        print(f'zero {fit["zero_deg"]:+.6f}° (SE {fit["zero_se_deg"]:.6f}°), height {fit["height_mm"]:+.5f} mm (SE {fit["height_se_mm"]:.5f}, positive {cfg["positive_height"]})')
        print(f'correlation {fit["correlation_zero_height"]:+.5f}, condition {fit["normalized_condition"]:.3f}, residual dof {fit["dof"]}')
    coverage = report["loo_coverage"]
    print(f'Leave-one-out tests {coverage["tested"]}/{coverage["total"]}')
    if coverage["tested"]:
        print(f'Flagged among tested peaks (|standardized residual| ≥ 3): {", ".join(report["suspect_ids"]) or "none"}')
    for item in coverage["untested"]:
        print(f'Untested {item["id"]}: {item["reason"]}')
    if "prospective_scan" in report:
        print("Prospective extra peaks, added one at a time:")
        for item in report["prospective_scan"]:
            precision = item["height_se_mm"]
            detail = f"height SE {precision:.5f} mm" if precision is not None else "rank deficient"
            print(f'  {item["id"]}: {detail}, untestable rows {len(item["untestable_after"])}')
    if "held_out" in report:
        results = report["held_out"]["peaks"]
        if report["joint"]:
            worst = max(results, key=lambda r: abs(r["standardized_discrepancy"]))
            print(f'Held-out prediction: {len(results)} checked, largest |discrepancy/SE| at {worst["id"]}: {abs(worst["standardized_discrepancy"]):.3f}')
        else:
            print(f'Held-out prediction: 0/{len(results)} checked, training design rank deficient')
    return 0


if __name__ == "__main__":
    sys.exit(main())
