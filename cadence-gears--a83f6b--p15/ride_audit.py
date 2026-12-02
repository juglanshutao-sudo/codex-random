"""Audit elapsed observation time and a rider-supplied, known-gear segment."""
from collections import Counter

# CSV times use seconds. Allow one nanosecond for decimal-to-binary rounding.
TIME_EPS = 1e-9


def exceeds_gap(seconds, limit):
    return seconds > limit + TIME_EPS


def reached_dwell(seconds, limit):
    return seconds >= limit - TIME_EPS


def timing(results, max_gap_s):
    """Partition every interval exactly once, including gaps and changing evidence."""
    by_state = Counter()
    by_band = Counter()
    gaps = []
    boundary_s = 0.
    for left, right in zip(results, results[1:]):
        duration = right['time_s'] - left['time_s']
        if exceeds_gap(duration, max_gap_s):
            gaps.append(dict(start_s=left['time_s'], end_s=right['time_s'], duration_s=duration))
        elif (left['state'], left['band']) == (right['state'], right['band']):
            by_state[left['state']] += duration
            if left['band']:
                by_band[left['band']] += duration
        else:
            boundary_s += duration
    return dict(elapsed_s=results[-1]['time_s'] - results[0]['time_s'],
                bracketed_state_s=dict(by_state), bracketed_band_s=dict(by_band),
                boundary_s=boundary_s, gap_s=sum(g['duration_s'] for g in gaps), gaps=gaps)


def check_anchor(results, expected, policy):
    """A known-gear control is independent evidence about current wheel/sensor setup."""
    audit = timing(results, policy['max_gap_s'])
    bands = audit['bracketed_band_s']
    assigned_s = sum(bands.values())
    # Include transitions, gaps, missing signals and abstentions in the denominator.
    elapsed = audit['elapsed_s']
    fractions = {band: seconds / elapsed for band, seconds in bands.items()} if elapsed else {}
    winner = max(fractions, key=fractions.get, default=None)
    support = sum(row['band'] == winner for row in results)
    status = 'insufficient'
    if (winner and fractions[winner] >= .8 and support >= 3
            and reached_dwell(bands[winner], policy['dwell_s'])):
        status = 'consistent' if winner == expected else 'mismatch'
    return dict(status=status, expected=expected, observed=winner, assigned_s=assigned_s,
                band_fraction_of_elapsed=fractions, timing=audit)
