"""Review multipoint cup records, retaining source observations and reasons for holds."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import StringIO
import json
import math
from pathlib import Path
import statistics
import tempfile

from chart import curve_svg
from retakes import write_retakes

COLUMNS = ['sample','test','tin','blows','tare_g','wet_g','dry_g','note']
MASS = ('tare_g','wet_g','dry_g')


def load(stream):
    reader = csv.DictReader(stream, strict=True)
    if sorted(reader.fieldnames or []) != sorted(COLUMNS):
        raise ValueError('CSV must contain each header exactly once: ' + ','.join(COLUMNS))
    groups = defaultdict(list)
    for record in reader:
        if None in record or None in record.values():
            raise ValueError(f'CSV line {reader.line_num}: wrong number of fields')
        record = {key: value.strip() for key, value in record.items()}
        if not record['sample'] or record['test'] not in {'LL','PL','NP'}:
            raise ValueError(f'CSV line {reader.line_num}: sample and one of LL, PL, NP required')
        record['line'] = reader.line_num
        groups[record['sample']].append(record)
    if not groups:
        raise ValueError('CSV contains no observations')
    return groups


def observe(record):
    row = dict(record, errors=[], water_g=None, soil_g=None, moisture_pct=None, n=None)
    err = row['errors']
    if row['test'] == 'NP':
        if any(row[k] for k in ('tin','blows',*MASS)) or not row['note']:
            err.append('NP_REQUIRES_NOTE_ONLY')
        return row
    if not row['tin']:
        err.append('TIN_MISSING')
    if row['test'] == 'LL':
        try:
            count = int(row['blows'])
            if count < 1 or str(count) != row['blows'] or count > 1_000_000:
                raise ValueError
            row['n'] = count
        except ValueError:
            err.append('BLOWS_INVALID')
    elif row['blows']:
        err.append('PL_HAS_BLOWS')
    try:
        tare, wet, dry = [Decimal(row[k]) for k in MASS]
        # A broad numeric envelope protects the regression and SVG axes from overflow.
        if any(not d.is_finite() or (d and abs(d.adjusted()) > 12) for d in (tare,wet,dry)):
            raise ValueError
        if not 0 < tare < dry <= wet:
            err.append('MASS_ORDER')
        else:
            water, soil = wet-dry, dry-tare
            moisture = 100*water/soil
            if moisture > Decimal('1e9') or soil < Decimal('1e-12'):
                raise ValueError
            row.update(water_g=float(water),soil_g=float(soil),moisture_pct=float(moisture))
    except (InvalidOperation, ValueError, OverflowError, ArithmeticError):
        err.append('MASS_INVALID')
    return row


def whole(value):
    return math.floor(value + 0.5)


def strongest_reversal(rows):
    """Return the largest moisture increase between distinct increasing blow counts."""
    by_count = defaultdict(list)
    for row in rows:
        by_count[row['n']].append(row)
    lowest = None
    pair = None
    largest = 0.0
    for n in sorted(by_count):
        for row in by_count[n]:
            if lowest is not None:
                increase = row['moisture_pct'] - lowest['moisture_pct']
                if increase > largest:
                    largest, pair = increase, [lowest, row]
        candidate = min(by_count[n], key=lambda r: r['moisture_pct'])
        if lowest is None or candidate['moisture_pct'] < lowest['moisture_pct']:
            lowest = candidate
    return largest, pair


def analyze(sample, records, spread, reversal_limit=1.0):
    obs = [observe(record) for record in records]
    # Same tin reused between LL and PL is allowed. Within a test the ID must be unique.
    ids = Counter((r['test'], r['tin']) for r in obs if r['tin'])
    for r in obs:
        if ids[r['test'], r['tin']] > 1:
            r['errors'].append('DUPLICATE_TIN')
    issues = []

    def issue(scope, code, rows, **details):
        entry = dict(scope=scope, code=code, lines=[r['line'] for r in rows], **details)
        if not rows:
            entry['context_lines'] = [r['line'] for r in obs]
        issues.append(entry)

    for r in obs:
        for code in r['errors']:
            issue(r['test'], code, [r])
    ll = [r for r in obs if r['test'] == 'LL']
    pl = [r for r in obs if r['test'] == 'PL']
    np = [r for r in obs if r['test'] == 'NP']
    np_valid = len(np) == 1 and not np[0]['errors'] and not pl
    fit = ll_pct = pl_pct = span = None
    if not ll and not np_valid:
        issue('LL','LL_MISSING',[])
    if ll:
        valid = [r for r in ll if not r['errors']]
        n = [r['n'] for r in valid]
        if len(set(n)) < 3:
            issue('LL','THREE_DISTINCT_COUNTS_REQUIRED', ll)
        if len(set(n)) < len(n):
            issue('LL','REPEATED_BLOWS', [r for r in valid if n.count(r['n']) > 1])
        if n and not min(n) <= 25 <= max(n):
            issue('LL','EXTRAPOLATION',valid)
        if n and (min(n) < 15 or max(n) > 35 or max(n)-min(n) < 10):
            issue('LL','COUNT_RANGE',valid)
        if len(set(n)) >= 3:
            ordered = sorted(set(n))
            in_bands = (15 <= ordered[0] <= 25 and 25 <= ordered[-1] <= 35
                        and any(20 <= count <= 30 for count in ordered[1:-1]))
            if not in_bands:
                issue('LL','COUNT_BANDS',valid)
        if len(set(n)) >= 2:
            rise, pair = strongest_reversal(valid)
            if rise > reversal_limit + 1e-10:
                issue('LL', 'MOISTURE_REVERSAL', pair, increase_pp=rise, limit_pp=reversal_limit)
            x = [math.log10(count) for count in n]
            y = [r['moisture_pct'] for r in valid]
            b, a = statistics.linear_regression(x,y)
            ll25 = a + b * math.log10(25)
            fit = dict(slope=b,intercept=a,diagnostic_ll25=ll25,
                       min_blows=min(n),max_blows=max(n))
            for r, xi, yi in zip(valid,x,y):
                r['residual_pp'] = yi - (a+b*xi)
            if b >= 0:
                issue('LL','NONDECREASING_FIT',valid)
            if ll25 < 0:
                issue('LL','NEGATIVE_INTERSECTION',valid)
            if not any(i['scope']=='LL' for i in issues):
                ll_pct = ll25
    if len(np) > 1 or (np and pl):
        issue('PL','NP_CONFLICT',np+pl)
    if pl or not np_valid:
        if len(pl) < 2:
            issue('PL','PL_REPEATS_REQUIRED',pl)
        values = [r['moisture_pct'] for r in pl if not r['errors']]
        if values:
            span = max(values)-min(values)
            if span > spread and not math.isclose(span,spread,abs_tol=1e-10,rel_tol=0):
                issue('PL','PL_SPREAD',pl)
            if not any(i['scope'] in ('PL','NP') for i in issues):
                pl_pct = statistics.mean(values)
    lw = None if ll_pct is None else whole(ll_pct)
    pw = None if pl_pct is None else whole(pl_pct)
    pi, basis = None, 'PENDING'
    if np_valid:
        pi, basis = 'NP','OPERATOR_OBSERVATION'
    elif lw is not None and pw is not None:
        if pw >= lw:
            pi, basis = 'NP','LIMIT_ORDER'
        else:
            pi, basis = lw-pw,'ROUNDED_LL_MINUS_PL'
    return dict(sample=sample,status='HOLD' if issues else 'READY',ll_pct=ll_pct,
                ll_whole=lw,pl_pct=pl_pct,pl_whole=pw,pl_span_pp=span,pi=pi,
                pi_basis=basis,fit=fit,issues=issues,observations=obs)


def run(source, destination, spread, reversal_limit=1.0):
    if not math.isfinite(reversal_limit) or reversal_limit < 0:
        raise ValueError('LL reversal limit must be a finite nonnegative number of percentage points')
    if not math.isfinite(spread) or spread < 0:
        raise ValueError('PL spread must be a finite number of percentage points ≥ 0')
    if destination.exists():
        raise ValueError(f'output already exists: {destination} (choose a new directory)')
    raw = source.read_bytes()
    worksheet = None
    if source.suffix.lower() == '.pdf':
        from form1624 import form_input
        original_csv, worksheet = form_input(raw, COLUMNS)
    else:
        original_csv = raw.decode('utf-8-sig')
    groups = load(StringIO(original_csv, newline=''))
    samples = [analyze(sample, records, spread, reversal_limit) for sample, records in groups.items()]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        out = Path(tmp) / 'audit'
        out.mkdir()
        for index,sample in enumerate(samples,1):
            points = [r for r in sample['observations'] if r['test']=='LL' and not r['errors']]
            sample['chart'] = None
            if points:
                name = f'curve-{index:03d}.svg'
                (out/name).write_text(curve_svg(sample, points),encoding='utf-8')
                sample['chart'] = name
        with (out/'ledger.csv').open('w',encoding='utf-8',newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['sample','status','LL_pct_whole','PL_pct_whole','PI_pp_or_NP','PI_basis','issue_codes','chart'])
            for s in samples:
                writer.writerow([s['sample'],s['status'],s['ll_whole'],
                                 'NP' if s['pi_basis']=='OPERATOR_OBSERVATION' else s['pl_whole'],
                                 s['pi'],s['pi_basis'], '|'.join(i['code'] for i in s['issues']),s['chart']])
        write_retakes(out/'retakes.csv', samples, spread)
        audit = dict(input=source.name,input_sha256=sha256(raw).hexdigest(),pl_spread_limit_pp=spread,ll_reversal_limit_pp=reversal_limit,
                     fit_method='OLS of water % on log10(blows), equal tin weights', samples=samples)
        if worksheet:
            (out/'normalized.csv').write_bytes(original_csv.encode('utf-8'))
            audit['worksheet'] = worksheet
            fitted = samples[0]['ll_pct']
            for field in ('ws.liquid.LL', 'ws.liquid.LL2'):
                saved = worksheet['recorded_final_fields'][field]
                if saved and fitted is not None:
                    try:
                        value = float(saved)
                    except ValueError:
                        continue
                    if math.isfinite(value):
                        worksheet.setdefault('ll_comparison_pp', {})[field] = fitted - value
        (out/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
        out.rename(destination)
    return samples


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path, help='UTF-8 raw CSV or saved FHWA 1624 Rev 02-07 fillable PDF')
    parser.add_argument('output', type=Path, help='new directory for ledger, audit and curves')
    parser.add_argument('--pl-spread', type=float, default=2.0, metavar='PP',
                        help='local repeat spread gate, percentage points (default 2)')
    parser.add_argument('--ll-reversal', type=float, default=1.0, metavar='PP',
                        help='hold LL when water content rises by more than this with higher blows (default 1 pp)')
    args = parser.parse_args()
    try:
        samples = run(args.csv,args.output,args.pl_spread,args.ll_reversal)
    except (ValueError,OSError,csv.Error) as exc:
        parser.exit(2,f'flow: {exc}\n')
    for s in samples:
        pl_display = 'NP' if s['pi_basis'] == 'OPERATOR_OBSERVATION' else s['pl_whole']
        print(f"{s['status']:5} {s['sample']}  LL={s['ll_whole']}  PL={pl_display}  PI={s['pi']}")
        for issue in s['issues']:
            origin = ('measurement lines', issue['lines']) if issue['lines'] else (
                'no measurement rows; sample context lines', issue['context_lines'])
            print('      ',issue['scope'],issue['code'],*origin)
