"""Rain-limited Green–Ampt infiltration for one continuous rainfall event."""
from dataclasses import dataclass
from math import fsum, isclose, log1p, ulp


@dataclass(frozen=True)
class Step:
    infiltration_mm: float
    runoff_mm: float
    peak_excess_mm_h: float
    onset_hours: float | None


def advance(start, rate, hours, conductivity, capillary):
    """Advance one constant-rate interval. All depths in mm, time in hours.

    capillary is wetting-front suction times the initial moisture deficit.
    onset_hours is relative to this interval and requires positive excess.
    The highest excess rate is the left limit at the end of the interval.
    """
    rain = rate * hours
    if rate <= conductivity:
        return Step(start + rain, 0.0, 0.0, None)
    if capillary == 0:
        absorbed = conductivity * hours
        return Step(start + absorbed, rain - absorbed, rate - conductivity, 0.0)

    threshold = conductivity * capillary / (rate - conductivity)
    onset = max(0.0, (threshold - start) / rate)
    if onset >= hours or isclose(onset, hours, rel_tol=0, abs_tol=8 * ulp(hours)):
        return Step(start + rain, 0.0, 0.0, None)
    ponded_start = start + rate * onset
    duration = hours - onset
    low, high = 0.0, rate * duration
    # Integrating dF / (1+A/F) over the ponded portion gives the elapsed K*t.
    for _ in range(65):
        increment = (low + high) / 2
        integrated = increment - capillary * log1p(increment / (ponded_start + capillary))
        if integrated > conductivity * duration:
            high = increment
        else:
            low = increment
    infiltrated = (low + high) / 2
    end = ponded_start + infiltrated
    return Step(end, max(0.0, rate * duration - infiltrated),
                max(0.0, rate - conductivity * (1 + capillary / end)), onset)


def simulate(storm, conductivity, capillary, *, trace=False):
    """Use whole segments or output at minute boundaries within each segment."""
    elapsed = 0
    infiltrated = peak = 0.0
    rains, excesses = [], []
    first_ponding = None
    samples = []
    for rate, minutes in storm:
        # Segment boundary values determine the physics even when a caller
        # requests finer output. Every minute is sampled from the same origin.
        start = infiltrated
        step = advance(start, rate, minutes / 60, conductivity, capillary)
        if first_ponding is None and step.onset_hours is not None:
            first_ponding = elapsed + 60 * step.onset_hours
        if trace:
            previous_f, previous_q = start, 0.0
            prior_excess = fsum(excesses)
            for minute in range(1, minutes + 1):
                point = advance(start, rate, minute / 60, conductivity, capillary)
                samples.append({
                    "end_min": elapsed + minute, "rain_mm_h": rate,
                    "infiltration_step_mm": point.infiltration_mm - previous_f,
                    "runoff_step_mm": point.runoff_mm - previous_q,
                    "infiltration_mm": point.infiltration_mm,
                    "runoff_mm": prior_excess + point.runoff_mm,
                    "peak_excess_in_step_mm_h": point.peak_excess_mm_h,
                })
                previous_f, previous_q = point.infiltration_mm, point.runoff_mm
        elapsed += minutes
        infiltrated = step.infiltration_mm
        rains.append(rate * minutes / 60)
        excesses.append(step.runoff_mm)
        peak = max(peak, step.peak_excess_mm_h)
    total_rain, runoff = fsum(rains), fsum(excesses)
    return {"rain_mm": total_rain, "infiltration_mm": infiltrated, "runoff_mm": runoff,
            "runoff_ratio": runoff / total_rain if total_rain else None,
            "peak_excess_mm_h": peak, "first_ponding_min": first_ponding}, samples
