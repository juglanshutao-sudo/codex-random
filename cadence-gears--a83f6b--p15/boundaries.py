"""Reproduce irregular sampling, dwell boundaries and a known-gear alias control."""
import argparse
import csv
import json
from pathlib import Path
from benchmark import cli
from cadence import INPUT, write_csv, write_json


def ride(path, samples):
    write_csv(path, INPUT, (dict(zip(INPUT, row)) for row in samples))


def snapshot(directory):
    directory.mkdir(parents=True, exist_ok=True)
    model = Path(__file__).resolve().parent / 'examples/model.json'
    src = directory / 'irregular.csv'
    report = directory / 'predictions.csv'
    # A switch at 2.6 s fails the 2.000 s dwell at 4.599, passes at 4.6.
    # A 3.001 s gap interrupts G1 → G2 continuity. G1 is the light band.
    series = [(0,3.05), (0.5,3.05), (2,3.05), (2.6,4.20), (4.599,4.20),
              (4.6,4.20), (7.6,3.05), (9.6,3.05), (12.601,4.20),
              (14.601,4.20), (15,0), (17,0), (18,3.05), (20,3.05)]
    ride(src, [(t,d*80*.06 if d else 18,80 if d else 0) for t,d in series])
    summary = json.loads(cli('infer',model,src,report))
    with report.open(encoding='utf-8',newline='') as stream:
        rows=list(csv.DictReader(stream))
    shifts = [float(r['time_s']) for r in rows if r['shift_from']]
    assert shifts == [4.6,9.6], shifts
    audit = summary['timing']
    assert len(audit['gaps']) == 1 and abs(audit['gap_s']-3.001)<1e-9
    accounted = audit['gap_s']+audit['boundary_s']+sum(audit['bracketed_state_s'].values())
    assert abs(accounted-audit['elapsed_s']) < 1e-9
    result = dict(shifts=shifts, irregular=audit, anchors={})
    for name, ratio, times in [('steady',3.05,[0,1,2,3,4]),('mis_scaled',4.20,[0,1,2,3,4]),
                               ('mostly_unobserved',4.20,[0,1,2,100])]:
        sample = directory/(name+'.csv')
        ride(sample, [(t,ratio*80*.06,80) for t in times])
        result['anchors'][name] = json.loads(cli('anchor',model,sample,'G1'))
    assert [r['status'] for r in result['anchors'].values()] == ['consistent','mismatch','insufficient']
    write_json(directory/'results.json',result)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir',type=Path)
    result=snapshot(parser.parse_args().output_dir)
    print(json.dumps(result,indent=2))
