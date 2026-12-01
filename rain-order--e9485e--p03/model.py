"""Rain-limited Green–Ampt infiltration for one continuous rainfall event."""
from dataclasses import dataclass
from math import log1p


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
    if onset >= hours:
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
    elapsed = total_rain = infiltrated = runoff = peak = 0.0
    first_ponding = None
    samples = []
    for rate, minutes in storm:
        interval = 1 if trace else minutes
        for _ in range(minutes // interval):
            step = advance(infiltrated, rate, interval / 60.0, conductivity, capillary)
            if first_ponding is None and step.onset_hours is not None:
                first_ponding = elapsed + 60 * step.onset_hours
            elapsed += interval
            total_rain += rate * interval / 60
            runoff += step.runoff_mm
            peak = max(peak, step.peak_excess_mm_h)
            if trace:
                samples.append({
                    "end_min": int(elapsed), "rain_mm_h": rate,
                    "infiltration_step_mm": step.infiltration_mm - infiltrated,
                    "runoff_step_mm": step.runoff_mm, "infiltration_mm": step.infiltration_mm,
                    "runoff_mm": runoff, "peak_excess_in_step_mm_h": step.peak_excess_mm_h,
                })
            infiltrated = step.infiltration_mm
    summary = {"rain_mm": total_rain, "infiltration_mm": infiltrated,
               "runoff_mm": runoff, "runoff_ratio": runoff / total_rain if total_rain else None,
               "peak_excess_mm_h": peak, "first_ponding_min": first_ponding}
    return summary, samples
