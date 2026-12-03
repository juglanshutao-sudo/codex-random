#!/usr/bin/env python3
"""Reproduce one survey, fit an observed distances CSV, or run paired experiments."""
import argparse
import csv
import json
from pathlib import Path

from model import Survey, fit
from study import experiments, survey_demo


def positive_int(text):
    n = int(text)
    if n < 0:
        raise argparse.ArgumentTypeError('seed must be nonnegative')
    return n


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command',required=True)
    survey = subs.add_parser('survey',help='simulate, fit and export a two-sided survey')
    obs = subs.add_parser('fit',help='fit distance_m observations without simulator truth')
    study = subs.add_parser('study',help='run the preregistered study')
    for sub in (survey,obs):
        sub.add_argument('--length-km',type=float,required=sub is obs,default=80)
        sub.add_argument('--width-m',type=float,required=sub is obs,default=100)
    for arg,default in [('density',30),('sigma-m',50),('g0',.65)]:
        survey.add_argument('--'+arg,type=float,default=default)
    survey.add_argument('--seed',type=positive_int,default=73000)
    survey.add_argument('--out',type=Path,required=True)
    obs.add_argument('csv',type=Path)
    study.add_argument('--repeats',type=int,default=400)
    study.add_argument('--seed',type=positive_int,default=73000)
    study.add_argument('--out',type=Path,required=True)
    a = p.parse_args()
    try:
        if a.command == 'survey':
            params = Survey(a.length_km,a.width_m,a.density,a.sigma_m,a.g0)
            output = survey_demo(params,a.seed,a.out)
        elif a.command == 'fit':
            with a.csv.open(newline='',encoding='utf-8-sig') as stream:
                reader = csv.DictReader(stream)
                if len(reader.fieldnames or []) != len(set(reader.fieldnames or [])):
                    raise ValueError('CSV requires unique column names')
                if 'distance_m' not in (reader.fieldnames or []):
                    raise ValueError('CSV requires the distance_m column in metres')
                distances = []
                for line, row in enumerate(reader,2):
                    try:
                        distances.append(float(row['distance_m']))
                    except (ValueError, TypeError) as exc:
                        raise ValueError(f'invalid distance_m on row {line}') from exc
            output = fit(distances,a.length_km,a.width_m)
        else:
            rows = experiments(a.out,a.repeats,a.seed)
            output = dict(cells=len(rows),replicates=len(rows)*a.repeats)
        print(json.dumps(output,allow_nan=False,indent=2))
    except (ValueError, OSError, OverflowError, csv.Error) as exc:
        p.exit(2,f'input/output error: {exc}\n')


if __name__ == '__main__':
    main()
