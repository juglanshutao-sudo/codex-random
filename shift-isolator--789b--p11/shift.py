"""Train and freeze a reference, score later cycles, compare paths and record review decisions."""
import argparse
import csv
import io
import json
from pathlib import Path
import sqlite3
import sys

from isolator import atomic, compare, database_files, digest, fit, read_model, read_rows, save_json, score, separate_files
from prepare import FEATURES, META
from regimes import condition_audit

STATES = ('confirmed', 'expected', 'investigate')


def load_queue(path):
    packet = json.loads(Path(path).read_bytes())
    if packet['sha256'] != digest(packet['queue']):
        raise ValueError('queue integrity mismatch')
    return packet['queue']


def case(queue, cycle):
    for c in queue['cases']:
        if c['cycle'] == cycle:
            return c
    raise ValueError(f'cycle {cycle} absent from queue')


def db_open(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute('''CREATE TABLE IF NOT EXISTS decisions (
        revision INTEGER PRIMARY KEY, model TEXT NOT NULL, reading TEXT NOT NULL,
        cycle INTEGER NOT NULL, state TEXT NOT NULL, note TEXT NOT NULL)''')
    return db


def metrics(cases, field):
    counts = dict(tp=0, fp=0, tn=0, fn=0, unlabeled=0)
    for c in cases:
        if c['label'] == '':
            counts['unlabeled'] += 1
            continue
        key = ('tp' if c['label'] == '1' else 'fp') if c[field] else ('fn' if c['label'] == '1' else 'tn')
        counts[key] += 1
    return counts


def build_queue(m, mid, rows, select):
    if select:
        rows = [r for r in rows if r[0] > m['cal_end']]
    if not rows or rows[0][0] <= m['cal_end']:
        raise ValueError('score input must have cycles later than calibration; use --select-future for a combined table')
    cases = []
    for cycle, label, x, raw in rows:
        iso, mad = score(m, x)
        cases.append(dict(cycle=cycle, label=label, reading=digest([cycle, x]), values=x,
                          iso_score=iso, mad_score=mad, iso_alert=iso > m['thresholds'][0],
                          mad_alert=mad > m['thresholds'][1],
                          context={k: raw[k] for k in META[2:] if k in raw}))
    cases.sort(key=lambda item: (-item['iso_score'], item['cycle']))
    return dict(model=mid, features=m['features'], thresholds=m['thresholds'], cases=cases)


def export_csv(q, dbpath, path):
    if dbpath and not Path(dbpath).is_file():
        raise ValueError('review database does not exist')
    history = {}
    if dbpath:
        with sqlite3.connect(f'{Path(dbpath).resolve().as_uri()}?mode=ro', uri=True) as db:
            query = 'SELECT reading,revision,state,note FROM decisions WHERE model=? ORDER BY revision'
            for reading, rev, state, note in db.execute(query, (q['model'],)):
                history[reading] = (rev, state, note)
    buf = io.StringIO(newline='')
    writer = csv.writer(buf, lineterminator='\n')
    context = sorted({k for c in q['cases'] for k in c['context']})
    prefix = ['rank','cycle','model','reading','iso_score','iso_alert','mad_score','mad_alert','label']
    suffix = [*context, 'review_revision','review_state','review_note']
    sensor_names = q['features']
    if set(sensor_names).intersection(prefix + suffix):
        sensor_names = ['sensor.' + f for f in sensor_names]
    writer.writerow([*prefix, *sensor_names, *suffix])
    for rank, c in enumerate(q['cases'], 1):
        writer.writerow([rank,c['cycle'],q['model'],c['reading'],c['iso_score'],int(c['iso_alert']),
                         c['mad_score'],int(c['mad_alert']),c['label'],*c['values'],
                         *(c['context'].get(k,'') for k in context),*history.get(c['reading'], ('','',''))])
    atomic(path, buf.getvalue().encode())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest='command', required=True)
    train = cmds.add_parser('fit', help='fit on label=0, calibrate on later label=0 cycles')
    train.add_argument('csv')
    train.add_argument('model')
    train.add_argument('--features', default=','.join(FEATURES))
    for name in ('train-end','cal-end'):
        train.add_argument('--' + name, type=int, required=True)
    train.add_argument('--trees', type=int, default=48)
    train.add_argument('--sample', type=int, default=64)
    train.add_argument('--seed', type=int, default=73)
    train.add_argument('--quantile', type=float, default=.95)
    rank = cmds.add_parser('score', help='rank later cycles from a frozen model')
    rank.add_argument('model')
    rank.add_argument('csv')
    rank.add_argument('queue')
    rank.add_argument('--select-future', action='store_true')
    paths = cmds.add_parser('compare', help='compare two cycles in one queue and export paths')
    paths.add_argument('model')
    paths.add_argument('queue')
    paths.add_argument('left', type=int)
    paths.add_argument('right', type=int)
    paths.add_argument('out')
    paths.add_argument('--tree', type=int, help='zero-based tree number; default exports all')
    feed = cmds.add_parser('review', help='append a decision to local SQLite review history')
    feed.add_argument('queue')
    feed.add_argument('database')
    feed.add_argument('cycle', type=int)
    feed.add_argument('state', choices=STATES)
    feed.add_argument('note')
    exp = cmds.add_parser('export', help='reopen queue and optionally join saved decisions')
    exp.add_argument('queue')
    exp.add_argument('out')
    exp.add_argument('--database')
    report = cmds.add_parser('evaluate', help='export confusion counts and cooler strata')
    report.add_argument('queue')
    report.add_argument('out')
    strata = cmds.add_parser('regimes', help='check calibration support and trace a case against its nearest reference')
    strata.add_argument('model')
    strata.add_argument('csv')
    strata.add_argument('queue')
    strata.add_argument('out')
    strata.add_argument('--group', choices=['cooler','valve','accumulator'], default='cooler')
    strata.add_argument('--cycle', type=int, required=True)
    a = p.parse_args()
    if a.command == 'fit':
        separate_files(a.model, a.csv)
        features = a.features.split(',')
        if any(not f or f in META for f in features) or len(set(features)) != len(features):
            raise ValueError('features must be unique sensor names distinct from labels and context')
        m, _ = fit(read_rows(a.csv, features), features, a.train_end, a.cal_end, a.trees, a.sample, a.seed, a.quantile)
        save_json(a.model, dict(sha256=digest(m), model=m))
        print(f"fit {len(m['train_ids'])} references, calibrated on {len(m['calibration_ids'])}; {a.model}")
    elif a.command == 'score':
        separate_files(a.queue, a.model, a.csv)
        m, mid = read_model(a.model)
        q = build_queue(m, mid, read_rows(a.csv, m['features']), a.select_future)
        save_json(a.queue, dict(sha256=digest(q), queue=q))
        print(f"ranked {len(q['cases'])} cycles; first cycle {q['cases'][0]['cycle']}")
    else:
        if a.command == 'review':
            for path in database_files(a.database):
                separate_files(path, a.queue)
        else:
            files = [a.queue]
            if getattr(a, 'model', None):
                files.append(a.model)
            if getattr(a, 'csv', None):
                files.append(a.csv)
            if getattr(a, 'database', None):
                files.extend(database_files(a.database))
            separate_files(a.out, *files)
        q = load_queue(a.queue)
        if a.command == 'regimes':
            m, mid = read_model(a.model)
            if q['model'] != mid:
                raise ValueError('queue belongs to a different model')
            result = condition_audit(m, q, read_rows(a.csv, m['features']), a.group, a.cycle)
            save_json(a.out, result)
        elif a.command == 'compare':
            m, mid = read_model(a.model)
            if q['model'] != mid:
                raise ValueError('queue belongs to a different model')
            items = [case(q, i) for i in (a.left, a.right)]
            rows = [(c['cycle'], c['label'], c['values']) for c in items]
            result = compare(m, *rows, range(len(m['trees'])) if a.tree is None else [a.tree])
            save_json(a.out, dict(model=mid, **result))
        elif a.command == 'review':
            c = case(q, a.cycle)
            if not a.note.strip():
                raise ValueError('a review needs a nonempty note')
            with db_open(a.database) as db:
                cur = db.execute('INSERT INTO decisions(model,reading,cycle,state,note) VALUES(?,?,?,?,?)',
                                 (q['model'], c['reading'], a.cycle, a.state, a.note))
                print(f'recorded revision {cur.lastrowid} for cycle {a.cycle}')
        elif a.command == 'export':
            export_csv(q, a.database, a.out)
        else:
            def pair(cases):
                return {name: metrics(cases, name+'_alert') for name in ('iso', 'mad')}
            cases = q['cases']
            groups = sorted({c['context']['cooler'] for c in cases if 'cooler' in c['context']})
            save_json(a.out, {'model': q['model'], 'cycles': len(cases), 'thresholds': q['thresholds'],
                              'overall': pair(cases), 'cooler': {g: pair([c for c in cases if c['context'].get('cooler') == g]) for g in groups}})


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as err:
        sys.exit('shift: ' + str(err))
