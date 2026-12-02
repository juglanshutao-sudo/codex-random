"""Locate MIDI cues in ticks, quarter notes and elapsed time."""
import argparse
from dataclasses import asdict
from fractions import Fraction
import json
from pathlib import Path

from tempo import parse


def source_label(source):
    return (f"track {source['track']} event {source['event']} byte {source['offset']}"
            if source is not None else "SMF default")


def table(report):
    print(f"PPQN {report['ppqn']}   end tick {report['end_tick']}   duration {report['duration_us']} us")
    if 'duration_bounds' in report:
        b = report['duration_bounds']
        print(f"Possible duration: {b['earliest_us']} to {b['latest_us']} us")
    for event in report['off_conductor_events']:
        action = 'included' if report['tempo_tracks'] == 'all' else 'ignored'
        print(f"Format 1 compatibility: off-conductor tempo {action}, {source_label(event)}, "
              f"tick {event['tick']}, {event['tempo']} us/quarter")
    print("Tempo changes")
    print("tick\tstart_us\tus_per_quarter\tsource")
    for row in report['segments']:
        print(f"{row['tick']}\t{row['start_us']}\t{row['us_per_quarter']}\t{source_label(row['source'])}")
        if len(row['events']) > 1:
            label = 'conflict' if row['conflict'] else 'identical'
            for event in row['events']:
                print(f"  {label}\t{event['tempo']}\t{source_label(event)}")
    if report['forward']:
        print("\nTick to time\ntick\tquarter_notes\ttime_us\tsegment_tick")
        for q in report['forward']:
            print(*(q[k] for k in ('tick', 'quarter_notes', 'time_us', 'segment_tick')), sep='\t')
            if 'bounds' in q:
                b = q['bounds']
                print(f"  possible time: {b['earliest_us']} to {b['latest_us']} us")
    if report['inverse']:
        print(f"\nTime to tick ({report['rounding']})")
        keys = ('requested_us', 'exact_tick', 'tick', 'quarter_notes', 'actual_us', 'residual_us',
                'requested_segment_tick', 'rounded_segment_tick')
        print(*keys, sep='\t')
        for q in report['inverse']:
            print(*(q[k] for k in keys), sep='\t')
            if 'bounds' in q:
                b = q['bounds']
                if b['coverage'] == 'all':
                    print(f"  possible tick: {b['earliest_tick']} to {b['latest_tick']}")
                else:
                    print(f"  some maps end before this time; earliest tick {b['earliest_tick']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path, help='SMF type 0 or 1, PPQN')
    parser.add_argument('--tick', action='append', type=int, default=[], help='integer tick (repeatable)')
    parser.add_argument('--seconds', action='append', default=[], help='elapsed seconds as decimal or fraction (repeatable)')
    parser.add_argument('--us', action='append', default=[], help='elapsed microseconds (repeatable)')
    parser.add_argument('--round', dest='rounding', choices=['floor','ceil','nearest'], default='nearest',
                        help='nearest rounds half-ticks upward (default)')
    parser.add_argument('--conflict', choices=['error','first','last'], default='error',
                        help='order by track then event, both zero-based (default: error)')
    parser.add_argument('--tempo-tracks', choices=['all', 'conductor'], default='all',
                        help='include all tempo tracks or only track 0; report off-conductor format-1 events')
    parser.add_argument('--bounds', action='store_true',
                        help='show attainable timing extrema over independent same-tick tempo choices')
    parser.add_argument('--json', action='store_true', help='machine-readable; exact rationals are strings')
    args = parser.parse_args()
    try:
        m = parse(args.file.read_bytes(), args.conflict, args.tempo_tracks)
        report = {'format': m.fmt, 'tempo_tracks': m.tempo_tracks,
                  'off_conductor_events': [asdict(e) for e in m.off_conductor],
                  'ppqn': m.division, 'end_tick': m.end_tick, 'duration_us': str(m.end_us),
                  'conflict_policy': args.conflict, 'rounding': args.rounding,
                  'segments': list(m.rows()), 'forward': [], 'inverse': []}
        for tick in args.tick:
            report['forward'].append({'tick': tick, 'quarter_notes': str(Fraction(tick, m.division)),
                                     'time_us': str(m.time_at(tick)), 'segment_tick': m.segment_at(tick).tick})
        times = [Fraction(s) * 1000000 for s in args.seconds]
        times.extend(Fraction(s) for s in args.us)
        report['inverse'] = [m.locate(t, args.rounding) for t in times]
        if args.bounds:
            bounds = m.ambiguity()
            report['duration_bounds'] = bounds.times(m.end_tick)
            for row in report['forward']:
                row['bounds'] = bounds.times(row['tick'])
            for row, time in zip(report['inverse'], times):
                row['bounds'] = bounds.ticks(time)
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.exit(2, f"tempo-inverse: {error}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        table(report)


if __name__ == '__main__':
    main()
