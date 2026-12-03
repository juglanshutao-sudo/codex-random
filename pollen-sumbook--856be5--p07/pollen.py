#!/usr/bin/env python3
"""Offline, auditable fossil-pollen ledger. Python 3.10+, standard library."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

SCHEMA = {
    'preparations.csv': 'prep_id,sample_id,core,depth_cm,volume_cm3,batch_id,tablets',
    'batches.csv': 'batch_id,mean_spores_per_tablet',
    'scopes.csv': 'prep_id,scope_id,slide,first_field,last_field,marker_count',
    'counts.csv': 'prep_id,scope_id,taxon,count',
    'policy.csv': 'taxon,in_sum,definition',
}
PROFILE = 'core,sample_id,depth_cm,prep_id,taxon,metric,value,unit,status'.split(',')
AUDIT = 'core,sample_id,depth_cm,prep_id,taxon,in_sum,target_count,pollen_sum,observed_markers,batch_id,mean_spores_per_tablet,tablets,added_markers,volume_cm3,scope_ids'.split(',')
MISSING = PROFILE[:6] + ['reason']
DECIMAL = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z')


class DataError(ValueError):
    pass


def num(value, location, *, minimum=0, positive=False, whole=False, optional=False):
    if not value and optional:
        return None
    if len(value) > 60 or not DECIMAL.fullmatch(value):
        raise DataError(f'{location}: expected a finite decimal, found {value!r}')
    n = Fraction(value)
    if (minimum is not None and n < minimum) or (positive and n <= 0) or (whole and n.denominator != 1):
        raise DataError(f'{location}: out of range or invalid precision: {value!r}')
    return n


def fmt(n):
    if n is None:
        return ''
    if n.denominator == 1:
        return str(n.numerator)
    with localcontext() as ctx:
        ctx.prec = 15
        return format(Decimal(n.numerator) / Decimal(n.denominator), 'f')


def table(blob, name):
    reader = csv.DictReader(io.StringIO(blob.decode('utf-8-sig'), newline=''), strict=True)
    fields = SCHEMA[name].split(',')
    if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(fields):
        raise DataError(f'{name}: expected columns {SCHEMA[name]}')
    for row in reader:
        where = f'{name}:{reader.line_num}'
        if None in row or None in row.values():
            raise DataError(f'{where}: wrong field count')
        yield where, {key: val.strip() for key, val in row.items()}


def require(row, fields, where):
    for field in fields.split():
        if not row[field]:
            raise DataError(f'{where}: {field} is required')


def insert(mapping, key, row, where):
    if key in mapping:
        raise DataError(f'{where}: duplicate {key!r}')
    mapping[key] = row


def total(seq):
    seq = list(seq)
    return sum(seq) if seq and None not in seq else None


class Ledger:
    def __init__(self, folder, policy=None):
        self.blobs = {k: (Path(policy) if k == 'policy.csv' and policy else folder/k).read_bytes()
                      for k in SCHEMA}
        self.batches, self.preps, self.policy = {}, {}, {}
        self.scopes, self.counts = defaultdict(dict), {}
        self.batch_sources = {}
        for w, r in table(self.blobs['batches.csv'], 'batches.csv'):
            require(r, 'batch_id', w)
            mean = num(r['mean_spores_per_tablet'], w, positive=True, optional=True)
            insert(self.batches, r['batch_id'], mean, w)
            self.batch_sources[r['batch_id']] = w
        samples = {}
        for w, r in table(self.blobs['preparations.csv'], 'preparations.csv'):
            require(r, 'prep_id sample_id core depth_cm', w)
            r['depth_cm'] = num(r['depth_cm'], w, minimum=None)
            r['volume_cm3'] = num(r['volume_cm3'], w, positive=True, optional=True)
            r['tablets'] = num(r['tablets'], w, whole=True, optional=True)
            if r['batch_id'] and r['batch_id'] not in self.batches:
                raise DataError(f"{w}: unknown batch {r['batch_id']!r}")
            key = r['core'], r['sample_id']
            if samples.setdefault(key, r['depth_cm']) != r['depth_cm']:
                raise DataError(f'{w}: conflicting sample depth for {key!r}')
            r['source_row'] = w
            insert(self.preps, r['prep_id'], r, w)
        if not self.preps:
            raise DataError('preparations.csv: at least one preparation is required')
        for w, r in table(self.blobs['policy.csv'], 'policy.csv'):
            require(r, 'taxon definition', w)
            if r['in_sum'] not in ('0', '1'):
                raise DataError(f'{w}: in_sum must be 0 or 1')
            r['source_row'] = w
            insert(self.policy, r['taxon'], r, w)
        if not any(r['in_sum'] == '1' for r in self.policy.values()):
            raise DataError('policy.csv: include at least one taxon')
        for w, r in table(self.blobs['scopes.csv'], 'scopes.csv'):
            require(r, 'prep_id scope_id slide', w)
            prep = r['prep_id']
            if prep not in self.preps:
                raise DataError(f'{w}: unknown preparation {prep!r}')
            lo = num(r['first_field'], w, whole=True, positive=True, optional=True)
            hi = num(r['last_field'], w, whole=True, positive=True, optional=True)
            if (lo is None) != (hi is None) or (lo is not None and lo > hi):
                raise DataError(f'{w}: incomplete or reversed field interval')
            r['marker_count'] = num(r['marker_count'], w, whole=True, optional=True)
            r['source_row'] = w
            r['first_field'], r['last_field'] = (None if lo is None else int(lo)), (None if hi is None else int(hi))
            insert(self.scopes[prep], r['scope_id'], r, w)
        for scopes in self.scopes.values():
            if any(s['first_field'] is None for s in scopes.values()):
                if len(scopes) > 1:
                    raise DataError('a preparation-wide count cannot be combined with extra scopes')
                continue
            last = {}
            for r in sorted(scopes.values(), key=lambda s: s['first_field']):
                prev = last.get(r['slide'])
                if prev and r['first_field'] <= prev['last_field']:
                    raise DataError(f"{r['source_row']}: overlapping fields with {prev['source_row']}")
                last[r['slide']] = r
        for w, r in table(self.blobs['counts.csv'], 'counts.csv'):
            key = r['prep_id'], r['scope_id'], r['taxon']
            if key[0] not in self.preps or key[1] not in self.scopes[key[0]]:
                raise DataError(f'{w}: unknown preparation/scope {key[:2]!r}')
            if key[2] not in self.policy:
                raise DataError(f'{w}: undeclared taxon {key[2]!r}')
            insert(self.counts, key, (num(r['count'], w, optional=True), w), w)

    def values(self, prep):
        scopes = self.scopes[prep]
        return {taxon: total(self.counts.get((prep, scope, taxon), (None,))[0]
                             for scope in scopes) for taxon in self.policy}

    def compute(self, prep):
        p = self.preps[prep]
        scopes = self.scopes[prep]
        counts = self.values(prep)
        denominator = total(counts[t] for t, rule in self.policy.items() if rule['in_sum'] == '1')
        markers = total(scope['marker_count'] for scope in scopes.values())
        mean = self.batches.get(p['batch_id'])
        added = mean * p['tablets'] if mean is not None and p['tablets'] is not None else None
        if p['tablets'] == 0:
            added = 0
        percent_issues, conc_issues = [], []
        if denominator is None:
            percent_issues.append('pollen_sum_incomplete')
        elif denominator == 0:
            percent_issues.append('pollen_sum_zero')
        if markers is None:
            conc_issues.append('marker_unobserved')
        elif markers == 0:
            conc_issues.append('marker_zero')
        if added is None:
            conc_issues.append('dose_unknown')
        elif added == 0:
            conc_issues.append('dose_zero')
        if p['volume_cm3'] is None:
            conc_issues.append('volume_unknown')
        for taxon, target in counts.items():
            common = [] if target is not None else ['target_unobserved']
            if not scopes:
                common.insert(0, 'no_scope')
            percent_status, conc_status = common + percent_issues, common + conc_issues
            base = [p['core'], p['sample_id'], fmt(p['depth_cm']), prep, taxon]
            pct = None if percent_status else 100 * target / denominator
            conc = None if conc_status else target * added / (markers * p['volume_cm3'])
            profile = [base + ['percent', fmt(pct), '%', '|'.join(percent_status) or 'ok'],
                       base + ['concentration', fmt(conc), 'grains/cm3', '|'.join(conc_status) or 'ok']]
            audit = base + [self.policy[taxon]['in_sum'], fmt(target), fmt(denominator), fmt(markers),
                            p['batch_id'], fmt(mean), fmt(p['tablets']), fmt(added), fmt(p['volume_cm3']),
                            json.dumps(list(scopes), ensure_ascii=False)]
            yield profile, audit

    def trace(self, prep, taxon):
        if prep not in self.preps or taxon not in self.policy:
            raise DataError(f'unknown preparation/taxon {prep!r}/{taxon!r}')
        profile, audit = next((pp, a) for pp, a in self.compute(prep) if a[4] == taxon)
        scopes = []
        for sid, s in self.scopes[prep].items():
            parts = []
            for t, rule in self.policy.items():
                n, line = self.counts.get((prep, sid, t), (None, None))
                parts.append(dict(taxon=t, count=fmt(n), in_sum=rule['in_sum'],
                                  definition=rule['definition'], source=line, policy_row=rule['source_row']))
            scopes.append(dict(scope=sid, slide=s['slide'], first_field=s['first_field'],
                               last_field=s['last_field'], marker_count=fmt(s['marker_count']),
                               source=s['source_row'], counts=parts))
        return dict(profile=[dict(zip(PROFILE, row)) for row in profile],
                    audit=dict(zip(AUDIT, audit)), scopes=scopes,
                    preparation_row=self.preps[prep]['source_row'],
                    batch_row=self.batch_sources.get(self.preps[prep]['batch_id']))

    def export(self, dest):
        paths = ('profile.csv', 'audit.csv', 'missing.csv')
        with (dest/paths[0]).open('w', newline='', encoding='utf-8') as fp, \
             (dest/paths[1]).open('w', newline='', encoding='utf-8') as fa, \
             (dest/paths[2]).open('w', newline='', encoding='utf-8') as fm:
            wp, wa, wm = map(csv.writer, (fp, fa, fm))
            wp.writerow(PROFILE)
            wa.writerow(AUDIT)
            wm.writerow(MISSING)
            order = sorted(self.preps, key=lambda k: (self.preps[k]['core'], self.preps[k]['depth_cm'], k))
            for prep in order:
                for profile, audit in self.compute(prep):
                    wp.writerows(profile)
                    wa.writerow(audit)
                    for row in profile:
                        if row[-1] != 'ok':
                            wm.writerows(row[:6] + [reason] for reason in row[-1].split('|'))
        # Include the inputs actually used, even for an alternative policy.
        (dest/'inputs').mkdir()
        self.save(dest/'inputs')
        manifest = {k: hashlib.sha256(v).hexdigest() for k, v in self.blobs.items()}
        (dest/'inputs.sha256.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')

    def save(self, dest):
        for k, v in self.blobs.items():
            (dest/k).write_bytes(v)


def publish(dest, operation):
    if dest.exists():
        raise DataError(f'output exists: {dest}; choose a new directory')
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp)/'bundle'
        stage.mkdir()
        operation(stage)
        stage.rename(dest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for name, help_text in [('check','validate input CSV files'), ('import','save a verified copy of inputs'),
                            ('export','write profile, audit, missing reasons and replayable inputs'),
                            ('trace','show input rows and calculation for a taxon')]:
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument('folder', type=Path)
        cmd.add_argument('--policy', type=Path, help='use this denominator configuration')
        if name in ('import','export'):
            cmd.add_argument('destination', type=Path)
        if name == 'trace':
            cmd.add_argument('prep_id')
            cmd.add_argument('taxon')
    args = parser.parse_args(argv)
    try:
        book = Ledger(args.folder, args.policy)
        if args.command in ('import', 'export'):
            publish(args.destination, book.save if args.command == 'import' else book.export)
            print(f'{args.command}: {args.destination}')
        elif args.command == 'trace':
            print(json.dumps(book.trace(args.prep_id, args.taxon), ensure_ascii=False, indent=2))
        else:
            print(f'{len(book.preps)} preparations, {sum(map(len, book.scopes.values()))} scopes, '
                  f'{len(book.counts)} count rows, {len(book.policy)} declared taxa')
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
