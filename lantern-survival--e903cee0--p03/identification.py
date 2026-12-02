"""Integer-day endpoints for the realized cohort's restricted mean."""
from fractions import Fraction


def completions(sample, horizon):
    """Yield two attainable latent failure days per row, preserving every observation."""
    for observed, event in sample:
        if event:
            yield observed, observed
        else:
            earliest = observed + 1
            latest_witness = max(earliest, horizon)
            yield earliest, latest_witness


def bounds(sample, horizon):
    """Sharp extrema conditional on these observations and the integer-day convention."""
    minimum = maximum = 0
    for early, late in completions(sample, horizon):
        minimum += min(early, horizon)
        maximum += min(late, horizon)
    n = len(sample)
    return dict(lower_days=float(Fraction(minimum, n)), upper_days=float(Fraction(maximum, n)),
                lower_total_days=minimum, upper_total_days=maximum)


if __name__ == "__main__":
    from naive import run_cli

    def witnesses(sample, horizon):
        """Construct two complete cohorts compatible with the time,event CSV."""
        rows = [dict(observed_day=t, event=e, early_failure=early, late_failure=late)
                for (t, e), (early, late) in zip(sample, completions(sample, horizon))]
        return dict(horizon=horizon, n=len(sample), **bounds(sample, horizon), witnesses=rows)

    run_cli(witnesses)
