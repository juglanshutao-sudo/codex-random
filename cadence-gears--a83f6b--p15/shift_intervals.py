"""Bracket net changes between sustained runs of observed gear assignments."""
from ride_audit import exceeds_gap, reached_dwell

FIELDS = ('from_band', 'from_label', 'to_band', 'to_label', 'after_s', 'by_s',
          'confirmed_s', 'width_s', 'evidence', 'reason', 'interior_samples')


def stable_runs(rows, policy):
    start = None
    confirmation = None
    previous = None
    for index, row in enumerate(rows):
        continuous = (previous is not None and row['band'] == previous['band']
                      and not exceeds_gap(row['time_s'] - previous['time_s'], policy['max_gap_s']))
        if not continuous or not row['band']:
            if confirmation is not None:
                yield start, index - 1, confirmation
            start = confirmation = None
        if row['band']:
            if start is None:
                start = index
            if confirmation is None and reached_dwell(row['time_s'] - rows[start]['time_s'], policy['dwell_s']):
                confirmation = index
        previous = row
    if confirmation is not None:
        yield start, len(rows) - 1, confirmation


def transitions(rows, policy, max_bridge_s):
    previous_run = None
    for start, finish, confirmed in stable_runs(rows, policy):
        if previous_run is not None:
            left = rows[previous_run]
            right = rows[start]
            if left['band'] != right['band']:
                section = rows[previous_run:start+1]
                width = right['time_s'] - left['time_s']
                reasons = set()
                if any(exceeds_gap(b['time_s'] - a['time_s'], policy['max_gap_s'])
                       for a,b in zip(section,section[1:])):
                    reasons.add('gap')
                for middle in section[1:-1]:
                    state = middle['state']
                    if state == 'assigned':
                        reasons.add('transient_assignment')
                    elif state != 'ambiguous':
                        reasons.add(state)
                if len(section) > 2 and exceeds_gap(width,max_bridge_s):
                    reasons.add('long_bridge')
                if reasons:
                    evidence = 'interrupted'
                elif len(section) == 2:
                    evidence = 'adjacent'
                else:
                    evidence = 'short_ambiguity'
                yield dict(from_band=left['band'], from_label=left['label'],
                           to_band=right['band'], to_label=right['label'],
                           after_s=left['time_s'], by_s=right['time_s'],
                           confirmed_s=rows[confirmed]['time_s'], width_s=round(width, 9),
                           evidence=evidence, reason=','.join(sorted(reasons)),
                           interior_samples=len(section)-2)
        # Resuming the same band only refreshes the most recent supported endpoint.
        previous_run = finish
