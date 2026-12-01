"""Rebuild deterministic telemetry, run the public CLI, and score separate truth."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys
from collections import Counter
from cadence import INPUT, write_csv, write_json, load_model

# Two different drivetrain pairs give the same effective development at G2.
DEVELOPMENTS = {'G1': 3.05, 'G2': 4.20, 'G3': 5.40, 'G4': 5.68}
BASE = Path(__file__).resolve().parent


def generate(directory):
    cal = []
    rng = random.Random(1123)
    for gear,n in [('G2',100),('G4',48),('G1',45),('G3',65),('G2',70),('G4',52)]:
        for _ in range(n):
            rpm = rng.uniform(62, 94)
            speed = DEVELOPMENTS[gear] * rpm * .06 * math.exp(rng.gauss(0,.013))
            cal.append(dict(zip(INPUT, (len(cal), round(speed,4), round(rpm,3)))))
    write_csv(directory/'calibration.csv', INPUT, cal)

    # Held ride has a different cadence waveform, shift schedule and noise draw.
    rng = random.Random(7241)
    ride, truth = [], []
    clean = [('G3',28),('G1',36),('G4',30),('G2',31),('G3',22)]
    stress = [('coasting',10),('G1',20),('missing',4),('G2',12),('outside',8),
              ('ambiguous',12),('stopped',5),('scale_alias',10),('equivalent',20),
              ('low_signal',5),('lag',16)]
    for section,segments in [('clean',clean),('stress',stress)]:
        for pos,(kind,n) in enumerate(segments):
            previous_rpm = None
            for j in range(n):
                t = len(ride)
                rpm = 75 + 17*math.sin(t / 7) + rng.uniform(-1.5,1.5)
                speed = round(DEVELOPMENTS.get(kind, 4.2) * rpm * .06 * math.exp(rng.gauss(0,.008)),4)
                band = kind if kind in DEVELOPMENTS else ''
                combo = ''
                if kind == 'coasting':
                    rpm, speed = 0, 23 - .25*j
                elif kind == 'missing':
                    rpm = ''
                elif kind == 'outside':
                    speed = round(11.2 * rpm * .06, 4)
                elif kind == 'ambiguous':
                    speed = round((5.4 * 5.68)**.5 * rpm * .06, 4)
                elif kind == 'stopped':
                    speed = rpm = 0
                elif kind == 'scale_alias':
                    band = 'G1'
                    speed = round(DEVELOPMENTS['G1'] * (4.20/3.05) * rpm * .06, 4)
                elif kind == 'equivalent':
                    band = 'G2'
                    combo = '34/17' if j < 10 else '50/25'
                elif kind == 'low_signal':
                    rpm = 3
                elif kind == 'lag':
                    band = 'G2'
                    rpm_now = 65 + 22*math.sin(j*1.7)
                    speed = round(4.2 * rpm_now * .06,4)
                    rpm = rpm_now if previous_rpm is None else previous_rpm
                    previous_rpm = rpm_now
                ride.append(dict(zip(INPUT,(t,speed,round(rpm,3) if rpm != '' else ''))))
                truth.append(dict(time_s=t,section=section,condition=kind,true_band=band,
                                  true_shift=int(section=='clean' and pos>0 and j==0),physical_pair=combo))
    write_csv(directory/'holdout.csv',INPUT,ride)
    write_csv(directory/'truth.csv',list(truth[0]),truth)


def cli(*args):
    proc = subprocess.run([sys.executable, str(BASE/'cadence.py'), *map(str,args)],
                          capture_output=True, text=True, check=True)
    return proc.stdout.strip()


def read(path):
    with path.open(encoding='utf-8',newline='') as stream:
        return list(csv.DictReader(stream))


def score(model, outputs, truth):
    groups = {}
    candidates = [(b['id'], b['mean_log']) for b in model['bands']]
    for r,t in zip(outputs,truth,strict=True):
        assert float(r['time_s']) == float(t['time_s'])
        scope = 'clean' if t['section']=='clean' else t['condition']
        g = groups.setdefault(scope,dict(rows=0,states=Counter(),eligible=0,assigned=0,correct=0,
                                         baseline_correct=0))
        g['rows'] += 1
        g['states'][r['state']] += 1
        if t['true_band']:
            g['eligible'] += 1
            g['assigned'] += bool(r['band'])
            g['correct'] += r['band'] == t['true_band']
            if r['development_m']:
                x = math.log(float(r['development_m']))
                predicted = min(candidates,key=lambda c: abs(c[1]-x))[0]
                g['baseline_correct'] += predicted == t['true_band']
    for g in groups.values():
        for key,num,den in [('coverage','assigned','eligible'),('accuracy_all','correct','eligible'),
                            ('accuracy_assigned','correct','assigned'),('nearest_center_all','baseline_correct','eligible')]:
            g[key] = round(g[num]/g[den],4) if g[den] else None
    preds = [(float(r['time_s']),r['shift_from'],r['band']) for t,r in zip(truth,outputs)
             if t['section']=='clean' and r['shift_from']]
    shifts = [(int(t['time_s']),truth[i-1]['true_band'],t['true_band'])
              for i,t in enumerate(truth) if t['true_shift']=='1']
    matches = []
    for t,a,b in shifts:
        match = next((p for p in preds if p[1:]==(a,b) and abs(p[0]-t)<=3),None)
        if match:
            matches.append(match[0]-t)
            preds.remove(match)
    return dict(groups=groups,clean_shifts=len(shifts),matched=len(matches),extra_clean=len(preds),delay_s=matches)


def run(directory):
    directory.mkdir(parents=True,exist_ok=True)
    generate(directory)
    model_path = directory/'model.json'
    cli('fit',directory/'calibration.csv',model_path,'--bands',4)
    original = model_path.read_bytes()
    cli('infer',model_path,directory/'holdout.csv',directory/'predictions.csv')
    cli('label',model_path,'G2','2.00 ratio · 34/17 or 50/25',directory/'labeled.json')
    cli('infer',directory/'labeled.json',directory/'holdout.csv',directory/'corrected.csv')
    model = load_model(model_path)
    before = read(directory/'predictions.csv')
    after = read(directory/'corrected.csv')
    result = score(model,before,read(directory/'truth.csv'))
    assert original == model_path.read_bytes()
    assert all({**a,'label':b['label']} == b for a,b in zip(before,after,strict=True))
    assert all(b['label']=='2.00 ratio · 34/17 or 50/25' for b in after if b['band']=='G2')
    result['calibration_sha256'] = model['training']['input_sha256']
    result['holdout_sha256'] = hashlib.sha256((directory/'holdout.csv').read_bytes()).hexdigest()
    assert result['calibration_sha256'] != result['holdout_sha256']
    thresholds = result['groups']['clean']
    result['clean_pass'] = (thresholds['coverage'] >= .9 and thresholds['accuracy_all'] >= .9 and
                            result['clean_shifts']==result['matched'] and result['extra_clean']==0)
    write_json(directory/'evaluation.json', result)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    if not result['clean_pass']:
        raise SystemExit(1)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output_dir',type=Path)
    run(parser.parse_args().output_dir)
