"""Measure individual Kepler-18 c/d transits and compare their timing residuals.

Run python timing.py after python fetch_data.py. Requires NumPy, SciPy, Astropy.
All times used in fits are BKJD, i.e. BJD_TDB minus 2454833.0.
"""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from astropy.io import fits
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import brentq, minimize_scalar
from scipy.signal import find_peaks
from astropy.timeseries import LombScargle

ROOT = Path(__file__).resolve().parent
# Initial epochs (converted to BKJD), periods, durations, impact parameters and
# radius ratios from Table 4 of Cochran et al. 2011. b is used only as a mask.
SOURCE = "https://doi.org/10.1088/0067-0049/197/1/7"
GEOMETRY = {
    "b": dict(epoch=133.5068, period=3.504725, duration=2.076 / 24),
    "c": dict(epoch=334.0883, period=7.64159, duration=3.488 / 24,
              impact=0.593, radius_ratio=0.04549, ingress=0.229 / 24),
    "d": dict(epoch=336.1776, period=14.85888, duration=3.679 / 24,
              impact=0.767, radius_ratio=0.05782, ingress=0.459 / 24),
}
MINUTES = 1440
HALF_WINDOW = 0.42
MAX_SHIFT = 40 / MINUTES


def read_lightcurve():
    with (ROOT / "data/manifest.json").open() as handle:
        files = json.load(handle)["files"]
    quarters = []
    cadences = []
    for entry in files:
        with fits.open(ROOT / "data" / entry["filename"]) as hdus:
            table, header = hdus[1].data, hdus[1].header
            assert header["TIMESYS"] == "TDB" and header["BJDREFI"] + header["BJDREFF"] == 2454833
            t, flux, err = (table[k].astype(float) for k in ("TIME", "PDCSAP_FLUX", "PDCSAP_FLUX_ERR"))
            ok = np.isfinite(t + flux + err) & (flux > 0) & (err > 0) & (table["SAP_QUALITY"] == 0)
            scale = np.median(flux[ok])
            quarters.append(np.column_stack((t[ok], flux[ok] / scale, err[ok] / scale,
                                            np.full(ok.sum(), entry["quarter"]))))
            cadences.append(header["TIMEDEL"])
    data = np.concatenate(quarters)
    assert np.all(np.diff(data[:, 0]) > 0)
    return data.T, float(np.median(cadences))


def integrated_shape(planet, cadence, limb=(0.40, 0.25)):
    """Integrate occulted flux over stellar annuli, then over the cadence."""
    g = GEOMETRY[planet]
    radius, impact, duration = g["radius_ratio"], g["impact"], g["duration"]
    x = np.linspace(0, 0.20, 2001)
    chord_speed = 2 * np.sqrt((1 + radius)**2 - impact**2) / duration
    separation = np.hypot(impact, x * chord_speed)
    # A ring at r is occulted over angle 2*acos(cosine). Midpoint quadrature
    # suffices because only the normalized time-dependent deficit is used.
    ring = (np.arange(1500) + 0.5) / 1500
    mu = np.sqrt(1 - ring**2)
    intensity = 1 - limb[0] * (1 - mu) - limb[1] * (1 - mu)**2
    cosine = (separation[:, None]**2 + ring**2 - radius**2) / (2 * separation[:, None] * ring)
    deficit = np.sum(np.arccos(np.clip(cosine, -1, 1)) * (intensity * ring), axis=1)
    x = np.r_[-x[:0:-1], x]
    deficit = np.r_[deficit[:0:-1], deficit]
    primitive = cumulative_trapezoid(deficit, x, initial=0)
    avg = (np.interp(x + cadence / 2, x, primitive) - np.interp(x - cadence / 2, x, primitive)) / cadence
    return x, avg / np.max(avg)


def phase(time, planet):
    g = GEOMETRY[planet]
    return (time - g["epoch"] + g["period"] / 2) % g["period"] - g["period"] / 2


def measure_event(data, cadence, planet, expected, shape):
    g = GEOMETRY[planet]
    half_width = g["duration"] / 2
    time, flux, error, quarter = data
    left, right = np.searchsorted(time, [expected - HALF_WINDOW, expected + HALF_WINDOW])
    t, y, e = time[left:right], flux[left:right], error[left:right]
    q = quarter[left:right]
    dt = t - expected
    # Single quarter, well-sampled transit and a baseline on both sides.
    if len(t) < 20 or len(set(q)) != 1:
        return None, "gap_or_quarter_boundary"
    for other, geom in GEOMETRY.items():
        if other == planet:
            continue
        # Keep the transit center plus timing tolerance and exposure away
        # from other predicted events. Also remove them from the local baseline.
        mask_width = geom["duration"] / 2 + cadence / 2 + 12 / MINUTES
        if abs(phase(expected, other)) < half_width + cadence / 2 + 12 / MINUTES + mask_width:
            return None, "overlapping_transits"
        keep = np.abs(phase(t, other)) > mask_width
        t, dt, y, e = t[keep], dt[keep], y[keep], e[keep]
    support = dt[np.abs(dt) < half_width + 1.5 * cadence]
    outer = np.abs(dt) > half_width + MAX_SHIFT + cadence / 2
    edge_mid = half_width - g["ingress"] / 2
    if (len(support) < 6 or support[0] > -half_width or support[-1] < half_width
            or np.min(abs(support - edge_mid)) > 0.70 * cadence
            or np.min(abs(support + edge_mid)) > 0.70 * cadence
            or np.sum(outer & (dt < 0)) < 5 or np.sum(outer & (dt > 0)) < 5):
        return None, "incomplete_baseline_or_transit"

    # Remove isolated discrepant OUT-of-transit data relative to local trend.
    baseline = np.column_stack((np.ones(len(dt)), dt))
    outfit = np.linalg.lstsq(baseline[outer], y[outer], rcond=None)[0]
    r = y - baseline @ outfit
    mad = 1.4826 * np.median(abs(r[outer] - np.median(r[outer])))
    keep = (~outer) | (abs(r - np.median(r[outer])) < 5 * max(mad, np.median(e)))
    dt, y, e, baseline = dt[keep], y[keep], e[keep], baseline[keep]
    weighted = (y - np.median(y)) / e

    def fit(shift, details=False):
        deficit = np.interp(dt - shift, *shape, left=0, right=0)
        design = np.column_stack((baseline, -deficit)) / e[:, None]
        pars = np.linalg.lstsq(design, weighted, rcond=None)[0]
        chi = np.sum((weighted - design @ pars)**2)
        return (chi, pars, design) if details else chi

    opt = minimize_scalar(fit, method="bounded", bounds=(-MAX_SHIFT, MAX_SHIFT),
                          options={"xatol": 1e-8})
    shift = opt.x
    chi, pars, design = fit(shift, details=True)
    noise_scale = max(1, chi / (len(y) - 4))
    depth_sigma = np.sqrt(noise_scale * np.linalg.inv(design.T @ design)[2, 2])
    if not opt.success or pars[2] < 5 * depth_sigma:
        return None, "low_significance_or_fit_failure"
    threshold = chi + noise_scale
    if min(fit(-MAX_SHIFT), fit(MAX_SHIFT)) <= threshold:
        return None, "unbounded_time_uncertainty"
    lower = brentq(lambda s: fit(s) - threshold, -MAX_SHIFT, shift)
    upper = brentq(lambda s: fit(s) - threshold, shift, MAX_SHIFT)
    sigma = (upper - lower) * MINUTES / 2
    if sigma > 8:
        return None, "uncertainty_over_eight_minutes"
    return {"time_bkjd": expected + shift, "sigma_min": sigma,
            "sigma_minus_min": (shift - lower) * MINUTES, "sigma_plus_min": (upper - shift) * MINUTES,
            "quarter": int(q[0]), "n_cadences": len(y)}, None


def measure_series(data, cadence, planet, limb=(0.40, 0.25)):
    seed = GEOMETRY[planet]
    shape = integrated_shape(planet, cadence, limb)
    epochs = np.arange(np.ceil((data[0, 0] - seed["epoch"]) / seed["period"]),
                       1 + np.floor((data[0, -1] - seed["epoch"]) / seed["period"]), dtype=int)
    events = []
    rejected = Counter()
    for epoch in epochs:
        expected = seed["epoch"] + epoch * seed["period"]
        event, reason = measure_event(data, cadence, planet, expected, shape)
        if event is None:
            rejected[reason] += 1
        else:
            event["epoch"] = int(epoch)
            events.append(event)

    epochs = np.array([d["epoch"] for d in events])
    times = np.array([d["time_bkjd"] for d in events])
    errors = np.array([d["sigma_min"] for d in events])
    design = np.column_stack((np.ones(len(epochs)), epochs))
    clock = np.linalg.lstsq(design / errors[:, None], times / errors, rcond=None)[0]
    residuals = (times - design @ clock) * MINUTES
    for event, residual in zip(events, residuals):
        event["oc_min"] = residual
    return {"n_accepted": len(events), "n_predicted": len(events) + sum(rejected.values()),
            "rejected": dict(rejected), "seed": seed, "epoch_bkjd": clock[0], "period_d": clock[1],
            "time_range_bkjd": [times[0], times[-1]], "median_sigma_min": np.median(errors),
            "rms_oc_min": np.sqrt(np.mean(residuals**2)), "events": events}


def common_bins(series, start, width):
    grouped = {}
    for letter in ("c", "d"):
        for event in series[letter]["events"]:
            k = int(np.floor((event["time_bkjd"] - start) / width))
            grouped.setdefault(k, {}).setdefault(letter, []).append(event)
    points = []
    for k, group in sorted(grouped.items()):
        if any(len(group.get(p, ())) < 2 for p in ("c", "d")):
            continue
        lower = start + k * width
        row = {"start_bkjd": lower, "end_bkjd": lower + width, "mid_bkjd": lower + width / 2}
        for letter, events in group.items():
            w = 1 / np.array([event["sigma_min"] for event in events])**2
            row[letter] = {"n": len(events), "oc_min": np.average([e["oc_min"] for e in events], weights=w),
                           "sigma_min": np.sqrt(1 / np.sum(w))}
        points.append(row)
    corr = np.corrcoef([p["c"]["oc_min"] for p in points], [p["d"]["oc_min"] for p in points])[0, 1]
    return {"width_days": width, "origin_bkjd": start, "min_events_per_planet": 2,
            "n_common_bins": len(points), "pearson_r": corr, "bins": points}


def oscillation_estimates(series):
    """Independent descriptive searches on unbinned residuals of each planet."""
    frequencies = np.linspace(1 / 500, 1 / 80, 10001)
    beat = 1 / abs(2 / series["d"]["period_d"] - 1 / series["c"]["period_d"])
    result = {"search_range_days": [80, 500], "n_trial_frequencies": len(frequencies),
              "predicted_beat_days": beat, "phase_reference_bkjd": 850.0,
              "method": "Weighted floating-mean Lomb-Scargle on each unbinned residual sequence. Standard power is the fractional improvement in weighted chi-square over a constant mean. The sampling window is the squared modulus of the normalized weighted Fourier transform of observation times. The competing peak is the strongest other local maximum at least one inverse data span away in frequency. No false-alarm or period-interval inference.",
              "series": {}}
    phases = []
    for key in ("c", "d"):
        events = series[key]["events"]
        t = np.array([e["time_bkjd"] for e in events]) - result["phase_reference_bkjd"]
        y = np.array([e["oc_min"] for e in events])
        err = np.array([e["sigma_min"] for e in events])
        if len(t) < 4 or np.ptp(y) == 0:
            result["series"][key] = {"status": "insufficient_timing_variation"}
            continue
        power = LombScargle(t, y, err).power(frequencies, method="cython", normalization="standard")
        best = int(np.argmax(power))
        local_maxima = find_peaks(power)[0]
        other = [i for i in local_maxima if abs(frequencies[i] - frequencies[best]) > 1 / np.ptp(t)]
        second = max(other, key=lambda i: power[i]) if other else None
        weight = 1 / err**2
        angle = 2 * np.pi * frequencies[:, None] * t
        window = ((np.cos(angle) @ weight)**2 + (np.sin(angle) @ weight)**2) / weight.sum()**2
        window_peak = int(np.argmax(window))
        phase = 2 * np.pi * t / beat
        design = np.column_stack((np.ones(len(t)), np.cos(phase), np.sin(phase)))
        _, a, b = np.linalg.lstsq(design / err[:, None], y / err, rcond=None)[0]
        phases.append(np.degrees(np.arctan2(b, a)))
        result["series"][key] = {
            "status": "boundary_maximum" if best in (0, len(power) - 1) else "interior_maximum",
            "best_period_days": 1 / frequencies[best], "best_standard_power": power[best],
            "other_peak_days": 1 / frequencies[second] if second is not None else None,
            "other_peak_power": power[second] if second is not None else None,
            "sampling_window_at_best": window[best], "sampling_window_max": window[window_peak],
            "sampling_window_max_period_days": 1 / frequencies[window_peak],
            "semiamplitude_min_at_predicted_beat": np.hypot(a, b),
            "phase_degrees_at_predicted_beat": phases[-1],
        }
    if len(phases) == 2:
        result["phase_separation_degrees_at_predicted_beat"] = abs((phases[0] - phases[1] + 180) % 360 - 180)
    return result


def main():
    data, cadence = read_lightcurve()
    series = {p: measure_series(data, cadence, p) for p in ("c", "d")}
    first = float(np.floor(data[0, 0]))
    primary = common_bins(series, first, 45)
    sensitivity = []
    for origin, width in [(first, 30), (first, 60), (first + 22.5, 45)]:
        alternative = common_bins(series, origin, width)
        sensitivity.append({k: v for k, v in alternative.items() if k != "bins"})
    alternate = {p: measure_series(data, cadence, p, limb=(0.15, 0.15)) for p in ("c", "d")}
    limb_check = {"quadratic_limb_coefficients": [0.15, 0.15],
                  "pearson_r_45d": common_bins(alternate, first, 45)["pearson_r"],
                  "median_abs_change_oc_min": {}}
    for p in ("c", "d"):
        nominal = {e["epoch"]: e["oc_min"] for e in series[p]["events"]}
        differences = [abs(e["oc_min"] - nominal[e["epoch"]]) for e in alternate[p]["events"]
                       if e["epoch"] in nominal]
        limb_check["median_abs_change_oc_min"][p] = np.median(differences)
    result = {
        "target": "Kepler-18 (KIC 8644288)", "source": SOURCE,
        "method": "Quality-zero Kepler PDCSAP_FLUX Q0-Q17. Table 4 geometry and ephemerides only initialize the windows and symmetric templates. Single-event depth, linear local baseline and transit center are fitted to the flux. The fixed stellar limb coefficients are u1=0.40 and u2=0.25 (quadratic intensity profile). Templates are averaged over the full long cadence. Each accepted series gets its own new inverse-variance linear ephemeris.",
        "uncertainty": "Profile chi-square delta=1 after increasing any underestimated formal photometric noise by the local reduced chi-square scale. Reported scalar is the mean of the two interval half-widths in minutes. Shape, ephemeris, and correlated-noise uncertainty are excluded.",
        "binning": "Disjoint time bins anchored at the floor of the first quality-zero observation, with at least two measurements per planet. Within each bin each planet is summarized by an inverse-variance weighted mean. Pearson r across the common bin means is descriptive; neighboring bins follow the same underlying signal.",
        "cadence_min": cadence * MINUTES, "time_system": "BKJD = BJD_TDB - 2454833.0",
        "series": series, "comparison": primary, "sensitivity": sensitivity,
        "oscillation": oscillation_estimates(series), "limb_profile_sensitivity": limb_check,
    }
    path = ROOT / "timing.json"
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    for planet, values in series.items():
        print(planet, {k: v for k, v in values.items() if k not in ("events", "seed")})
    for comp in [primary, *sensitivity]:
        print({k: v for k, v in comp.items() if k != "bins"})


if __name__ == "__main__":
    main()
