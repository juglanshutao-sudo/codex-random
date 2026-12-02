"""Fixed-kit availability on the integer-minute start axis."""
from counter import label, minute, need


def availability(desk, target, duration, start, end):
    lo, hi = minute(start), minute(end)
    need(desk.clock is not None, "empty counter")
    need(desk.clock <= lo < hi, "search must start at/after counter time and before horizon end")
    need(type(duration) is int and duration > 0, "duration must be a positive number of minutes")
    items = desk.items_for(target)
    latest = hi - duration
    blocked, unknown, assumptions = [], [], []

    def block(first, last, serial, kind, **details):
        first, last = max(lo, first), min(latest, last)
        if first <= last:
            blocked.append((first, last, dict(serial=serial, kind=kind,
                first_start=label(first), last_start=label(last), **details)))

    for serial in items:
        asset = desk.item(serial)
        clean = asset['clean']
        if asset['repair']:
            unknown.append(dict(serial=serial, kind='repair', reason=asset['repair']))
        ready = asset['ready']
        if ready is not None and ready > lo:
            block(lo, ready-1, serial, 'actual-cleaning', ready=label(ready))
        for key, row in desk.bookings.items():
            if row['state'] == 'out' and serial in row['outstanding']:
                if desk.clock >= row['end']:
                    unknown.append(dict(serial=serial, kind='overdue', booking=key, due=label(row['end'])))
                    continue
                assumptions.append(dict(serial=serial, booking=key, expected_return=label(row['end'])))
                kind = 'expected-return'
            elif row['state'] == 'reserved' and serial in row['items']:
                kind = 'reservation'
            else:
                continue
            # s < busy_end and s + duration + clean > busy_start, on whole minutes.
            release = row['end'] + clean
            block(row['start']-duration-clean+1, release-1, serial, kind, booking=key,
                  busy_start=label(row['start']), use_end=label(row['end']), clean_minutes=clean,
                  ready=label(release))

    ranges = []
    cursor = lo
    for first, last, _ in sorted(blocked, key=lambda span: span[:2]):
        if cursor < first:
            ranges.append((cursor, first-1))
        cursor = max(cursor, last+1)
    if cursor <= latest:
        ranges.append((cursor, latest))
    if unknown:
        ranges = []
    earliest = dict(start=label(ranges[0][0]), end=label(ranges[0][0]+duration)) if ranges else None
    if latest < lo:
        status = 'too-short'
    elif unknown:
        status = 'unknown'
    else:
        status = 'available' if ranges else 'no-slot'
    return dict(as_of=label(desk.clock), target=target, members=list(items), duration=duration,
                search_start=label(lo), search_end=label(hi), status=status, earliest=earliest,
                start_ranges=[dict(first=label(a), last=label(b)) for a,b in ranges],
                blockers=[details for _,_,details in blocked], unknown=unknown, assumptions=assumptions)
