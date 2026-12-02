"""Estimate effective bicycle gear bands from wheel speed and crank cadence."""
import argparse
import csv
import hashlib
import json
import math
import os
from collections import Counter
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from mixture import fit, posterior
from shift_intervals import FIELDS as SHIFT_FIELDS, transitions
from ride_audit import timing, check_anchor, exceeds_gap, reached_dwell

INPUT = ('time_s', 'speed_kmh', 'cadence_rpm')
OUTPUT = (*INPUT, 'state', 'band', 'label', 'development_m', 'candidate', 'posterior', 'distance_sd', 'shift_from')
DEFAULTS = dict(min_cadence=20., min_speed=1., min_posterior=.80, max_sd=3.5,
                dwell_s=2., max_gap_s=3., stable_log_step=.07)


def atomic_write(path, writer):
    path = Path(path)
    with NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', newline='',
                            delete=False) as tmp:
        try:
            writer(tmp)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def write_json(path, obj):
    atomic_write(path, lambda f: json.dump(obj, f, ensure_ascii=False, allow_nan=False, indent=2))


def write_csv(path, fields, rows):
    def output(f):
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    atomic_write(path, output)


def telemetry(path):
    rows = []
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or any(reader.fieldnames.count(h) != 1 for h in INPUT):
            raise ValueError(f"expected one of each CSV header: {', '.join(INPUT)}")
        for line, raw in enumerate(reader, 2):
            try:
                if None in raw or any(raw[h] is None for h in INPUT):
                    raise ValueError("field count mismatch")
                row = [float(raw[h]) if raw[h].strip() else None for h in INPUT]
                if row[0] is None or any(v is not None and (not math.isfinite(v) or v < 0) for v in row):
                    raise ValueError("expected finite, nonnegative telemetry; blank sensors mean missing")
                if rows and row[0] <= rows[-1][0]:
                    raise ValueError("time_s must increase strictly")
                rows.append(tuple(row))
            except ValueError as e:
                raise ValueError(f"{path}, row {line}: {e}") from e
    if not rows:
        raise ValueError("ride CSV has no samples")
    return rows


def feature(row, cfg):
    _, speed, cad = row
    if speed is None or cad is None:
        return 'missing', None
    if speed == 0:
        return ('stopped' if cad == 0 else 'low_signal'), None
    if cad == 0:
        return 'coasting', None
    if speed < cfg['min_speed'] or cad < cfg['min_cadence']:
        return 'low_signal', None
    return 'pedaling', math.log(speed) - math.log(cad) + math.log(1000 / 60)


def calibrate(rows, k):
    cfg = DEFAULTS.copy()
    previous = None
    xs = []
    for row in rows:
        _, x = feature(row, cfg)
        if (x is not None and previous is not None and not exceeds_gap(row[0] - previous[0], cfg['max_gap_s'])
                and abs(x-previous[1]) <= cfg['stable_log_step']):
            xs.append(x)
        previous = None if x is None else (row[0], x)
    ll, comps, steps = fit(xs, k)
    bands = [dict(id=f'G{i}', label=f'G{i}', mean_log=m, sd_log=s, weight=w)
             for i, (m, s, w) in enumerate(comps, 1)]
    return dict(format='cadence-gears/1', feature='log_metres_per_crank_revolution',
                policy=cfg, bands=bands, training=dict(rows=len(rows), stable_rows=len(xs),
                log_likelihood=ll, iterations=steps))


def load_model(path):
    obj = json.loads(Path(path).read_text(encoding='utf-8'))
    def finite(v):
        return type(v) in (int, float) and math.isfinite(v)
    if not isinstance(obj, dict) or obj.get('format') != 'cadence-gears/1' or obj.get('feature') != 'log_metres_per_crank_revolution':
        raise ValueError("unsupported model format or feature")
    cfg = obj.get('policy')
    if (not isinstance(cfg, dict) or set(cfg) != set(DEFAULTS) or
            any(not finite(v) or v <= 0 for v in cfg.values()) or cfg['min_posterior'] > 1):
        raise ValueError('invalid model policy')
    bands = obj.get('bands')
    if not isinstance(bands, list) or not 1 <= len(bands) <= 24:
        raise ValueError('invalid model bands')
    prev = -math.inf
    for i,b in enumerate(bands, 1):
        if (not isinstance(b, dict) or b.get('id') != f'G{i}' or not isinstance(b.get('label'), str)
                or not b['label'].strip() or not all(finite(b.get(key)) for key in ('mean_log','sd_log','weight'))
                or b['mean_log'] <= prev or b['sd_log'] < .015 or not 0 < b['weight'] <= 1):
            raise ValueError('invalid model component')
        prev = b['mean_log']
    if abs(sum(b['weight'] for b in bands)-1) > 1e-7:
        raise ValueError('invalid mixture weight sum')
    return obj


def infer(model, rows):
    cfg = model['policy']
    comps = [(b['mean_log'], b['sd_log'], b['weight']) for b in model['bands']]
    results = []
    previous_time = pending_since = None
    pending = confirmed = ''
    for row in rows:
        t = row[0]
        state,x = feature(row,cfg)
        out = dict.fromkeys(OUTPUT, '')
        out.update(zip(INPUT,row))
        if x is not None:
            probs, _ = posterior(x, comps)
            j = probs.index(max(probs))
            band = model['bands'][j]
            z = abs(x - comps[j][0]) / comps[j][1]
            out.update(development_m=round(math.exp(x),6), candidate=band['id'],
                       posterior=round(probs[j],6), distance_sd=round(z,6))
            if z > cfg['max_sd']:
                state = 'outside'
            elif probs[j] < cfg['min_posterior']:
                state = 'ambiguous'
            else:
                state = 'assigned'
                out.update(band=band['id'], label=band['label'])
        out['state'] = state
        if previous_time is not None and exceeds_gap(t - previous_time, cfg['max_gap_s']):
            confirmed = pending = ''
        if state in ('missing','coasting','stopped','low_signal','outside'):
            confirmed = pending = ''
        elif state == 'ambiguous':
            # No continuity claim across a region of unknown duration.
            confirmed = pending = ''
        else:
            if out['band'] != pending:
                pending, pending_since = out['band'], t
            if reached_dwell(t - pending_since, cfg['dwell_s']) and pending != confirmed:
                out['shift_from'] = confirmed
                confirmed = pending
        previous_time = t
        results.append(out)
    return results


def ensure_distinct(paths):
    resolved = [Path(p).resolve() for p in paths]
    if len(set(resolved)) != len(paths):
        raise ValueError('input and output paths must be distinct')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    train = sub.add_parser('fit', help='learn bands from a steady calibration ride')
    train.add_argument('ride')
    train.add_argument('model')
    train.add_argument('--bands', required=True, type=int)
    pred = sub.add_parser('infer', help='annotate a new ride with a frozen model')
    pred.add_argument('model')
    pred.add_argument('ride')
    pred.add_argument('output')
    shifts = sub.add_parser('shifts', help='export observed intervals that bracket net gear changes')
    shifts.add_argument('model')
    shifts.add_argument('ride')
    shifts.add_argument('output')
    shifts.add_argument('--bridge-s', type=float, default=4.,
                        help='widest short ambiguity interval, in seconds (default 4)')
    anchor = sub.add_parser('anchor', help='check a steady known-gear ride against the saved model')
    anchor.add_argument('model')
    anchor.add_argument('ride')
    anchor.add_argument('expected', help='band independently known to be engaged for this entire file')
    rename = sub.add_parser('label', help='save a copy with a corrected band name')
    rename.add_argument('model')
    rename.add_argument('band')
    rename.add_argument('name')
    rename.add_argument('output')
    a = parser.parse_args()
    if a.action == 'fit':
        ensure_distinct([a.ride, a.model])
        model = calibrate(telemetry(a.ride), a.bands)
        model['training']['input_sha256'] = hashlib.sha256(Path(a.ride).read_bytes()).hexdigest()
        write_json(a.model, model)
        print(json.dumps(model['training']))
    elif a.action == 'infer':
        ensure_distinct([a.model, a.ride, a.output])
        model = load_model(a.model)
        results = infer(model, telemetry(a.ride))
        write_csv(a.output, OUTPUT, results)
        print(json.dumps(dict(states=Counter(r['state'] for r in results),
                              confirmed_shifts=sum(bool(r['shift_from']) for r in results),
                              timing=timing(results, model['policy']['max_gap_s']))))
    elif a.action == 'shifts':
        ensure_distinct([a.model, a.ride, a.output])
        if not math.isfinite(a.bridge_s) or a.bridge_s <= 0:
            raise ValueError('bridge-s must be positive and finite')
        model = load_model(a.model)
        results = infer(model, telemetry(a.ride))
        events = list(transitions(results, model['policy'], a.bridge_s))
        write_csv(a.output, SHIFT_FIELDS, events)
        print(json.dumps(dict(changes_by_evidence=Counter(e['evidence'] for e in events),
                              max_ambiguity_span_s=a.bridge_s)))
    elif a.action == 'anchor':
        model = load_model(a.model)
        if a.expected not in {b['id'] for b in model['bands']}:
            raise ValueError('unknown expected band ID')
        result = check_anchor(infer(model, telemetry(a.ride)), a.expected, model['policy'])
        print(json.dumps(result))
    else:
        ensure_distinct([a.model, a.output])
        model = load_model(a.model)
        match = next((b for b in model['bands'] if b['id'] == a.band), None)
        if not match or not a.name.strip():
            raise ValueError('supply an existing band ID and nonempty label')
        match['label'] = a.name.strip()
        write_json(a.output, model)
        print(f"{a.band} → {match['label']}")


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        sys.exit(f"cadence: {error}")
