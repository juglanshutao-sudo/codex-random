"""Compare common-filter delay profiles on controlled or measured records."""
import argparse
import csv
from dataclasses import asdict
from datetime import date
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np

from model import Condition, defaults, estimate, filter_check, peaks, population, study
from report import observed_plot, study_plot

TRIAL_COLUMNS = ('condition','partition','trial','method','fitted_rho','first_lag',
                 'second_lag','first_ccf','second_ccf','exact_hit','any_above','both_true_above')


def save_json(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def csv_rows(path,columns,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        output=csv.writer(f,lineterminator='\n')
        output.writerow(columns)
        output.writerows(rows)


def conditions(path):
    if path is None:
        return defaults()
    items=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(items,list) or not items or len(items)>24:
        raise ValueError('config must be an array of 1–24 condition objects')
    result=[]
    for obj in items:
        if not isinstance(obj,dict):
            raise ValueError('each condition must be an object')
        try:
            result.append(Condition(**obj).check())
        except TypeError as err:
            raise ValueError(str(err)) from err
    if len({c.name for c in result})!=len(result):
        raise ValueError('condition names must be unique')
    return result


def run_study(args,out):
    cases=conditions(args.config)
    summaries,rows,profiles=[],[],[]
    first=None
    for c in cases:
        summary,records,curves=study(c)
        if first is None:
            first=curves
        summaries.append(summary)
        rows.extend(records)
        theory={'raw':population(c,0),'oracle':population(c,c.rho)}
        for method,curve in curves:
            for k,v in enumerate(curve):
                truth=theory[method][k] if method in theory else ''
                profiles.append((c.name,0,method,k,v,truth))
    csv_rows(out/'trials.csv',TRIAL_COLUMNS,rows)
    csv_rows(out/'profiles.csv',('condition','signal_trial','method','lag','sample_ccf','population_ccf'),profiles)
    save_json(out/'config.json',[asdict(c) for c in cases])
    save_json(out/'summary.json',summaries)
    study_plot(summaries,first,out/'study.png')
    for s in summaries:
        r=s['results']
        ci=r['fitted']['paired_vs_raw']['ci95']
        print(f"{s['condition']['name']}: raw {r['raw']['recovery']:.1%}, fitted {r['fitted']['recovery']:.1%}, paired Δ 95% [{ci[0]:+.3f}, {ci[1]:+.3f}]")


def numbers(column):
    # Integer counter readings may have a baseline larger than binary64 can
    # represent. Remove that origin exactly before any conversion to float.
    try:
        integers = [int(value) for value in column]
    except ValueError:
        return np.asarray(column,dtype=float)
    offsets = [value-integers[0] for value in integers]
    span = max(map(abs,offsets)) or 1
    return np.array([value/span for value in offsets])


def read_pair(path):
    dates,xx,yy=[],[],[]
    with path.open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames or not {'x','y'}<=set(reader.fieldnames):
            raise ValueError('CSV needs x and y columns, and optional ISO date')
        for line,row in enumerate(reader,2):
            try:
                for key,values in [('x',xx),('y',yy)]:
                    value=row[key]
                    if not value or not value.strip():
                        raise ValueError('empty numeric field')
                    values.append(value.strip())
                if 'date' in reader.fieldnames:
                    dates.append(date.fromisoformat(row['date']))
            except (ValueError,TypeError) as err:
                raise ValueError(f'invalid number or date at CSV line {line}') from err
    if len(xx)<10:
        raise ValueError('at least 10 ordered observations are required')
    if dates:
        steps={(b-a).days for a,b in zip(dates,dates[1:])}
        if len(steps)!=1 or min(steps)<=0:
            raise ValueError('dates must increase at one constant interval')
    return numbers(xx),numbers(yy)


def inspect(args,out):
    x,y=read_pair(args.csv)
    L=args.max_lag
    if not 1<=L<=min(256,len(x)-9):
        raise ValueError('max-lag must leave at least eight common response times (and be 1–256)')
    fitted,curves=estimate(x,y,L)
    csv_rows(out/'ccf.csv',('lag','raw','fitted'),
             ((k,curves['raw'][k],curves['fitted'][k]) for k in range(L+1)))
    diagnostic,acf=filter_check(x,fitted)
    csv_rows(out/'input_acf.csv',('lag','raw_input_acf','fitted_input_residual_acf'),
             ((k+1,u,v) for k,(u,v) in enumerate(zip(acf['raw'],acf['fitted']))))
    stats={'input_filter_check':diagnostic,'input_sha256':hashlib.sha256(args.csv.read_bytes()).hexdigest(),'n':len(x),
           'max_lag':L,'common_pairs':len(x)-1-L,'fitted_rho':fitted,
           'top_abs_lags':{m:peaks(v).tolist() for m,v in curves.items()}}
    save_json(out/'summary.json',stats)
    observed_plot(x,y,curves,L,diagnostic,acf,out/'observed.png')
    test=diagnostic['ljung_box']['fitted']
    if test['p_approx'] is None:
        print('Input filter check unavailable:',test['unavailable_reason'])
    else:
        print(f"Input residual Ljung–Box Q({test['df']})={test['q']:.3f}, approximate p={test['p_approx']:.4g}")
    print(f"{len(x)} rows, fitted ρ {fitted:.4f}; top two raw / fitted lags = {stats['top_abs_lags']}")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('study',help='run calibrated paired simulation')
    s.add_argument('--config',type=Path,help='JSON array; see examples/condition.json')
    i=sub.add_parser('inspect',help='scan your regular, ordered x/y CSV')
    i.add_argument('--csv',required=True,type=Path)
    i.add_argument('--max-lag',default=12,type=int)
    for parser in (s,i):
        parser.add_argument('--out',required=True,type=Path,help='new output directory')
    args=p.parse_args()
    try:
        target=args.out
        if target.exists():
            raise ValueError('output already exists; choose a new directory')
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            staged=Path(tmp)/'result'
            staged.mkdir()
            (run_study if args.command=='study' else inspect)(args,staged)
            staged.rename(target)
    except (ValueError,OSError,OverflowError) as err:
        p.exit(2,f'echo-lags: {err}\n')
    print('Saved',target)


if __name__=='__main__':
    main()
