"""Evaluate shift brackets on held-out irregular rides, including unobserved excursions."""
import argparse
import csv
import json
import math
from pathlib import Path
import random
from statistics import median
from benchmark import cli
from cadence import INPUT, write_csv, write_json

DEVELOPMENTS = {'G1': 3.05, 'G2': 4.20, 'G3': 5.40, 'G4': 5.68}
CONDITIONS = ('clean', 'overlap', 'gap', 'coasting', 'hidden_excursion', 'long_overlap')


def observations(condition, seed):
    rng = random.Random(seed)
    # True changes are continuous physical times fixed before sensor sampling.
    changes = [(10.25, 'G3'), (24.35, 'G4'), (40.60, 'G2')]
    if condition == 'hidden_excursion':
        changes.insert(1, (23.4, 'G1'))
    samples = []
    timestamp = 0.
    while timestamp < 52:
        band = 'G1'
        for event, new_band in changes:
            if timestamp >= event:
                band = new_band
        hide = 21.2 < timestamp < 27.4
        cadence = 75 + 9*math.sin(timestamp / 5.3) + rng.uniform(-2,2)
        ratio = DEVELOPMENTS[band] * math.exp(rng.gauss(0, .003))
        if ((condition == 'overlap' and abs(timestamp - 24.35) < .7)
                or (condition == 'long_overlap' and abs(timestamp - 24.35) < 2.7)):
            ratio = math.sqrt(5.40*5.68)
        speed = ratio * cadence * .06
        if condition == 'coasting' and hide:
            cadence = 0
        if condition == 'hidden_excursion' and hide:
            cadence = None
        if condition != 'gap' or not hide:
            samples.append(dict(zip(INPUT,(timestamp, round(speed,4), None if cadence is None else round(cadence,4)))))
        timestamp = round(timestamp + rng.choice([.4,.6,.8,1.]), 2)
    return samples, changes


def read_csv(path):
    with path.open(encoding='utf-8',newline='') as stream:
        return list(csv.DictReader(stream))


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    model = Path(__file__).resolve().parent / 'examples/model.json'
    stats = []
    events_truth = []
    for idx,condition in enumerate(CONDITIONS):
        for replicate in range(2):
            seed = 8170 + idx*10 + replicate
            run = f'{condition}-{seed}'
            data = directory/(run+'.csv')
            samples, truth = observations(condition, seed)
            write_csv(data,INPUT,samples)
            truth_rows = [dict(run=run,time_s=t,band=b) for t,b in truth]
            events_truth.extend(truth_rows)
            # CLI sees only the sensor CSV. Evaluation reads event output afterwards.
            intervals = directory/(run+'-events.csv')
            cli('shifts',model,data,intervals)
            event_rows = read_csv(intervals)
            predictions = directory/(run+'-rows.csv')
            cli('infer',model,data,predictions)
            point_rows = [r for r in read_csv(predictions) if r['shift_from']]
            assert len(event_rows) == 3
            expected_classes = dict(clean='adjacent', overlap='short_ambiguity', gap='interrupted',
                                    coasting='interrupted', hidden_excursion='interrupted',
                                    long_overlap='interrupted')
            assert [r['evidence'] for r in event_rows] == ['adjacent',expected_classes[condition],'adjacent']
            for i,row in enumerate(event_rows):
                lower,upper,confirmation = map(float,(row['after_s'],row['by_s'],row['confirmed_s']))
                contained = [(t,b) for t,b in truth if lower < t <= upper]
                count = len(contained)
                assert count == (2 if condition=='hidden_excursion' and i==1 else 1)
                assert contained[-1][1] == row['to_band'] and confirmation >= upper+2-1e-9
                # V1/V2 confirmation-point baseline looks for this same change.
                point = next((float(p['time_s']) for p in point_rows
                              if p['shift_from']==row['from_band'] and p['band']==row['to_band']
                              and lower < float(p['time_s']) <= confirmation),None)
                stats.append(dict(run=run,condition=condition,evidence=row['evidence'],
                                  physical_changes_inside=count,width_s=round(upper-lower,3),
                                  lag_from_last_change_s=round(confirmation-contained[-1][0],3),
                                  baseline_confirmation_s=point,reason=row['reason']))
    # A short change of presentation threshold cannot upgrade hard data breaks.
    for run_name,limit,expected in [('overlap-8180',1,'interrupted'),
                                    ('hidden_excursion-8210',30,'interrupted'),
                                    ('long_overlap-8220',10,'short_ambiguity')]:
        destination = directory/(run_name+'-bridge-control.csv')
        cli('shifts',model,directory/(run_name+'.csv'),destination,'--bridge-s',limit)
        assert read_csv(destination)[1]['evidence'] == expected
    write_csv(directory/'truth.csv',('run','time_s','band'),events_truth)
    write_csv(directory/'per_event.csv',list(stats[0]),stats)
    localized = [r for r in stats if r['evidence'] != 'interrupted']
    widths = [r['width_s'] for r in localized]
    summary = dict(rides=len(CONDITIONS)*2,physical_changes=len(events_truth),endpoint_changes=len(stats),
                   localized=len(localized),short_ambiguity=sum(r['evidence']=='short_ambiguity' for r in stats),
                   interrupted=len(stats)-len(localized),baseline_points=sum(r['baseline_confirmation_s'] is not None for r in stats),
                   localized_width_median_s=median(widths),localized_width_max_s=max(widths),
                   interrupted_with_multiple_changes=sum(r['physical_changes_inside']>1 for r in stats))
    write_json(directory/'summary.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir',type=Path)
    run(parser.parse_args().output_dir)
