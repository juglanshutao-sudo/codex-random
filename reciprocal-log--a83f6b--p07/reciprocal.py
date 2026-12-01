#!/usr/bin/env python3
"""Check both sides of submitted CQ WW practice logs. All times are UTC."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import re
import sys

from dense import bucket_options
from matching import options


BANDS = [(1800, 2000, '160m'), (3500, 4000, '80m'), (7000, 7300, '40m'),
         (14000, 14350, '20m'), (21000, 21450, '15m'), (28000, 29700, '10m')]
MODES = {'CQ-WW-CW': 'CW', 'CQ-WW-SSB': 'PH'}
CALL = re.compile(r'[A-Z0-9]+(?:/[A-Z0-9]+)*\Z', re.ASCII)
MAX_WORK = 2_000_000


@dataclass(frozen=True)
class Contact:
    file: str
    line: int
    station: str
    peer: str
    frequency: int
    band: str
    mode: str
    stamp: str
    minute: int
    sent: tuple
    heard: tuple
    excluded: bool

    @property
    def ref(self):
        return f'{self.file}:{self.line}'


@dataclass
class Finding:
    status: str = ''
    peers: list = field(default_factory=list)
    detail: str = ''
    optional: bool = False


def parse(path):
    headers, records = {}, []
    started = ended = False
    line = 0
    try:
        with path.open(encoding='utf-8-sig') as source:
            for line, raw in enumerate(source, 1):
                raw = raw.strip()
                if not raw:
                    continue
                if ended:
                    raise ValueError('data after END-OF-LOG')
                tag, colon, value = raw.partition(':')
                tag, value = tag.upper(), value.strip()
                if not colon or not re.fullmatch(r'[A-Z0-9-]+', tag):
                    raise ValueError('expected a Cabrillo TAG: value')
                if not started and tag != 'START-OF-LOG':
                    raise ValueError('expected START-OF-LOG: 3.0')
                if tag in {'START-OF-LOG', 'CALLSIGN', 'CONTEST'}:
                    if tag in headers:
                        raise ValueError(f'duplicate {tag}')
                    headers[tag] = value.upper()
                    if tag == 'START-OF-LOG':
                        if value != '3.0':
                            raise ValueError('only Cabrillo 3.0 is supported')
                        started = True
                    if tag == 'CONTEST' and headers[tag] not in MODES:
                        raise ValueError('expected CQ-WW-CW or CQ-WW-SSB')
                    if tag == 'CALLSIGN' and not CALL.fullmatch(headers[tag]):
                        raise ValueError('invalid CALLSIGN')
                if tag == 'END-OF-LOG':
                    if value:
                        raise ValueError('unexpected END-OF-LOG value')
                    ended = True
                if tag not in {'QSO', 'X-QSO'}:
                    continue
                if 'CALLSIGN' not in headers or 'CONTEST' not in headers:
                    raise ValueError('require CALLSIGN and CONTEST before contacts')
                cols = value.upper().split()
                if len(cols) not in (10, 11) or (len(cols) == 11 and cols[-1] not in ('0', '1')):
                    raise ValueError('expected ten CQ WW fields plus optional transmitter 0 or 1')
                freq, mode, date, hm, a, rs, zs, b, rr, zr = cols[:10]
                if not re.fullmatch(r'[0-9]{4,5}', freq):
                    raise ValueError('frequency must be integer kHz on a CQ WW band')
                freq = int(freq)
                band = next((name for low, high, name in BANDS if low <= freq <= high), None)
                if not band or mode != MODES[headers['CONTEST']]:
                    raise ValueError('unsupported frequency or mode for this contest')
                if a != headers['CALLSIGN'] or not CALL.fullmatch(b) or a == b:
                    raise ValueError('sent call must equal CALLSIGN and remote call must be distinct')
                if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', date) or not re.fullmatch(r'[0-9]{4}', hm):
                    raise ValueError('expected UTC YYYY-MM-DD HHMM')
                t = datetime.strptime(date + ' ' + hm, '%Y-%m-%d %H%M')
                if t.strftime('%H%M') != hm:
                    raise ValueError('invalid UTC HHMM')
                rpt = r'[1-5][1-9][1-9]' if mode == 'CW' else r'[1-5][1-9]'
                for report, zone in ((rs, zs), (rr, zr)):
                    if not re.fullmatch(rpt, report):
                        raise ValueError(f'invalid {mode} signal report {report}')
                    if not re.fullmatch(r'[0-9]{1,2}', zone) or not 1 <= int(zone) <= 40:
                        raise ValueError(f'CQ zone must be 1–40, got {zone}')
                minute = t.toordinal() * 1440 + t.hour * 60 + t.minute
                records.append(Contact(path.name, line, a, b, freq, band, mode,
                                       f'{date} {hm}', minute, (rs, int(zs)),
                                       (rr, int(zr)), tag == 'X-QSO'))
        if not ended or 'CALLSIGN' not in headers or 'CONTEST' not in headers:
            raise ValueError('incomplete log; require START, CALLSIGN, CONTEST and END')
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f'{path}:{line}: {exc}') from exc
    return headers['CONTEST'], headers['CALLSIGN'], records


def differences(local, other):
    notes = []
    for sender, receiver in ((local, other), (other, local)):
        for i, label in enumerate(('report', 'zone')):
            if sender.sent[i] != receiver.heard[i]:
                notes.append(f'{sender.ref} sent {label} {sender.sent[i]}; '
                             f'{receiver.ref} copied {receiver.heard[i]}')
    return ' | '.join(notes)


def classify(block, window, findings):
    first = min(block[0].station, block[0].peer)
    a = [q for q in block if q.station == first]
    b = [q for q in block if q.station != first]
    if not a or not b:
        for q in block:
            findings[q] = Finding('no-reciprocal', detail='no reversed row within window on this band/mode')
        return
    times_a, times_b = [q.minute for q in a], [q.minute for q in b]
    cells = len(a) * len(b)
    if cells * (cells + len(a) + len(b)) > MAX_WORK:
        plan = bucket_options(times_a, times_b, window)
        if plan is None:
            for q in block:
                findings[q] = Finding('manual-cluster', detail=f'{len(a)} × {len(b)} timing cluster exceeds exact bucket or row-output budget')
            return
    else:
        plan = options(times_a, times_b, window)
    candidates = defaultdict(list)
    for i, j in sorted(plan.partners):
        candidates[a[i]].append(b[j])
        candidates[b[j]].append(a[i])
    free = {a[i] for i in plan.optional_left} | {b[j] for j in plan.optional_right}
    for q in block:
        peers = candidates[q]
        if not peers:
            in_window = [p for p in (b if q.station == first else a) if abs(p.minute - q.minute) <= window]
            status = 'unpaired-competing' if in_window else 'no-reciprocal'
            findings[q] = Finding(status, in_window, 'no partner in any optimum' if in_window else 'no reversed row within window on this band/mode')
        elif len(peers) > 1 or q in free:
            findings[q] = Finding('ambiguous', peers, 'multiple equally optimal assignments', q in free)
        else:
            diff = differences(q, peers[0])
            findings[q] = Finding('exchange-mismatch' if diff else 'confirmed', peers, diff)


def audit(paths, window):
    stations, contest, groups = {}, None, defaultdict(list)
    names, findings, contacts = set(), {}, []
    for path in paths:
        event, station, records = parse(path)
        if path.name in names:
            raise ValueError(f'duplicate filename {path.name}; source references must be unique')
        if station in stations:
            raise ValueError(f'{path}: duplicate submission for {station}')
        if contest and event != contest:
            raise ValueError(f'{path}: mixed contests {contest} and {event}')
        contest = event
        stations[station] = path.name
        names.add(path.name)
        contacts.extend(records)
    repeated = Counter((q.station, q.peer, q.band, q.mode) for q in contacts)
    for q in contacts:
        if q.peer not in stations:
            findings[q] = Finding('no-submission', detail=f'no log submitted for {q.peer}')
        else:
            groups[(*sorted((q.station, q.peer)), q.band, q.mode)].append(q)
    for records in groups.values():
        block = []
        for q in sorted(records, key=lambda x: (x.minute, x.file, x.line)):
            if block and q.minute - block[-1].minute > window:
                classify(block, window, findings)
                block = []
            block.append(q)
        if block:
            classify(block, window, findings)
    return contest, stations, sorted(contacts, key=lambda q: (q.station, q.line)), findings, repeated


def clock_notes(contacts, findings):
    offsets = defaultdict(lambda: defaultdict(list))
    for q in contacts:
        f = findings[q]
        if f.status in ('confirmed', 'exchange-mismatch'):
            offsets[q.station][q.peer].append(q.minute - f.peers[0].minute)
    notes = {}
    for station, peers in offsets.items():
        votes = defaultdict(list)
        for peer, gaps in peers.items():
            if len(set(gaps)) == 1 and abs(gaps[0]) >= 2:
                votes[gaps[0]].append(peer)
        for delta, supporters in votes.items():
            if len(supporters) >= 2:
                notes.setdefault(station, []).append(
                    f'{station} minus {",".join(sorted(supporters))}: {delta:+d} min; check relative clocks')
    return notes


def summary(result, selected, window, out):
    contest, stations, contacts, findings, _ = result
    counts = Counter(findings[q].status for q in contacts)
    print(f'{contest} | {len(stations)} submissions | {len(contacts)} total rows | ±{window} min UTC', file=out)
    print(f"Peer coverage: missing submission {counts['no-submission']}, "
          f"submitted {len(contacts) - counts['no-submission']} (source rows).", file=out)
    print(f'{len(selected)} rows in selected view.', file=out)
    missing = Counter()
    pairs = defaultdict(list)
    for q in selected:
        if findings[q].status == 'no-submission':
            missing[q.station] += 1
        else:
            pairs[tuple(sorted((q.station, q.peer)))].append(q)
    if missing:
        print('No-submission rows by submitting station: ' +
              ', '.join(f'{k} {v}' for k, v in sorted(missing.items())), file=out)
    for pair, rows in sorted(pairs.items()):
        grouped = defaultdict(list)
        for q in rows:
            grouped[findings[q].status].append(q)
        print(f'{" ↔ ".join(pair)}  |  {len(rows)} rows  |  --pair {" ".join(pair)}', file=out)
        for status, members in sorted(grouped.items()):
            print(f'    {status}: {len(members)}; first source {members[0].ref}', file=out)


def report(result, window, fmt, out, view='all', pair=None):
    contest, stations, contacts, findings, repeated = result
    clock = clock_notes(contacts, findings)
    selected = [q for q in contacts
                if (pair is None or {q.station, q.peer} == set(pair))
                and (view == 'all' or findings[q].status != 'no-submission')
                and (view != 'issues' or findings[q].status != 'confirmed')]
    if fmt == 'summary':
        summary(result, selected, window, out)
        return
    headings = ('source', 'station', 'worked', 'utc', 'khz', 'band', 'mode',
                'sent', 'copied', 'status', 'peer_sources', 'station_minus_peer_min',
                'optional_in_optimum', 'repeat_on_band', 'excluded_by_submitter', 'detail', 'station_clock_hint')
    writer = csv.writer(out) if fmt == 'csv' else None
    if writer:
        writer.writerow(headings)
    else:
        print(f'{contest}   |   {len(stations)} submitted logs   |   {len(contacts)} source rows   |   ±{window} min UTC', file=out)
        if view != 'all' or pair is not None:
            print(f'Selected {len(selected)} of {len(contacts)} source rows.', file=out)
        counts = Counter(findings[q].status for q in selected)
        print('Rows: ' + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())), file=out)
        for name in sorted(clock):
            print(*clock[name], sep='\n', file=out)
    for q in selected:
        f = findings[q]
        refs = ' '.join(p.ref for p in f.peers)
        gaps = ' '.join(f'{q.minute - p.minute:+d}' for p in f.peers)
        duplicate = repeated[q.station, q.peer, q.band, q.mode] > 1
        sent, heard = ('/'.join(map(str, ex)) for ex in (q.sent, q.heard))
        if writer:
            writer.writerow((q.ref, q.station, q.peer, q.stamp, q.frequency, q.band, q.mode, sent, heard,
                             f.status, refs, gaps, f.optional, duplicate, q.excluded, f.detail,
                             ' | '.join(clock.get(q.station, []))))
        else:
            flags = [name for name, active in [('repeat-on-band', duplicate), ('X-QSO', q.excluded),
                                               ('may remain unmatched', f.optional)] if active]
            suffix = ' [' + ', '.join(flags) + ']' if flags else ''
            print(f'{q.ref}  {q.station} → {q.peer}  {q.stamp}Z  {q.band} {q.mode}  {sent} / {heard}  {f.status}{suffix}', file=out)
            if refs:
                print(f'    peer rows {refs}  (local − peer minutes: {gaps})', file=out)
            if f.detail:
                print(f'    {f.detail}', file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs', nargs='+', type=Path, help='one local Cabrillo 3.0 log per station')
    parser.add_argument('--minutes', type=int, default=3, help='inclusive symmetric UTC tolerance, 0–60 (default 3)')
    parser.add_argument('--format', choices=['text', 'csv', 'summary'], default='text')
    parser.add_argument('--view', choices=['all', 'submitted', 'issues'], default='all',
                        help='all rows, rows with participating peers, or their unresolved/disputed rows')
    parser.add_argument('--pair', nargs=2, metavar=('CALL1', 'CALL2'), type=str.upper,
                        help='show only rows between two calls, in either direction')
    args = parser.parse_args()
    if args.pair and (args.pair[0] == args.pair[1] or not all(CALL.fullmatch(c) for c in args.pair)):
        parser.error('--pair needs two distinct callsigns')
    if not 0 <= args.minutes <= 60:
        parser.error('--minutes must be 0–60')
    try:
        result = audit(args.logs, args.minutes)
        report(result, args.minutes, args.format, sys.stdout, args.view, args.pair)
    except (ValueError, OSError) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
