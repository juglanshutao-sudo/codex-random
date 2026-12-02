"""Estimate a single black-ink lightness curve and plan a measured proof."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
import tempfile
from statistics import fmean
from tones import check_rows, fit, groups, inverse, measured_number, predict, scores

COLUMNS = ['group','patch','k','lstar']


def observations(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        table = csv.DictReader(stream, strict=True)
        if sorted(table.fieldnames or []) != sorted(COLUMNS):
            raise ValueError('CSV must have exactly group,patch,k,lstar columns')
        rows = list(table)
        if any(None in r for r in rows):
            raise ValueError('extra fields in CSV row')
        return check_rows(rows)


def restore(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('format') != 'tint-apprentice-v1':
        raise ValueError('unrecognized model format')
    # Regenerate the curve from saved labels to catch manual changes or corruption.
    model = fit(check_rows(data['observations']))
    if json.loads(json.dumps(model)) != data:
        raise ValueError('model content disagrees with its training observations')
    return model


def write_model(path, model):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as stream:
        temp = Path(stream.name)
        try:
            json.dump(model, stream, indent=2, allow_nan=False)
            stream.write('\n')
            stream.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    print(f"{path}: {len(model['groups'])} groups, {len(model['observations'])} patches, "
          f"{len(model['curve'])} knots", file=sys.stderr)


def independent(model, rows):
    shared = set(model['groups']).intersection(groups(rows))
    if shared:
        raise ValueError('reused group IDs: ' + ', '.join(sorted(shared)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    build = sub.add_parser('fit', help='select knot count by held-out groups')
    build.add_argument('csv',type=Path)
    build.add_argument('out',type=Path)
    for name in ('predict','inverse','evaluate','refit'):
        cmd = sub.add_parser(name)
        cmd.add_argument('model',type=Path)
        if name in ('predict','inverse'):
            cmd.add_argument('values',type=float,nargs='+',metavar='VALUE')
        else:
            cmd.add_argument('csv',type=Path)
        if name == 'refit':
            cmd.add_argument('out',type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == 'fit':
            if args.out.resolve() == args.csv.resolve():
                raise ValueError('model output would replace input CSV')
            write_model(args.out, fit(observations(args.csv)))
            return
        model = restore(args.model)
        curve = model['curve']
        if args.cmd in ('predict','inverse'):
            values = [measured_number(v,'query') for v in args.values]
            if args.cmd == 'predict':
                records = [dict(k=k,lstar=predict(curve,k)) for k in values]
            else:
                records = [dict(target_lstar=y, **inverse(curve,y)) for y in values]
            writer = csv.DictWriter(sys.stdout, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
            return
        rows = observations(args.csv)
        independent(model, rows)
        if args.cmd == 'refit':
            if args.out.resolve() in (args.csv.resolve(), args.model.resolve()):
                raise ValueError('refit requires a new model path')
            write_model(args.out, fit(check_rows(model['observations']+rows)))
            return
        by_group = {}
        for label in groups(rows):
            subset = [r for r in rows if r['group'] == label]
            by_group[label] = {name:scores(model[name],subset) for name in ('curve','baseline')}
        macro = {name:fmean(g[name]['mae'] for g in by_group.values()) for name in ('curve','baseline')}
        print(json.dumps(dict(groups=by_group, macro_mae=macro), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        parser.exit(2, f'tint: {exc}\n')


if __name__ == '__main__':
    main()
