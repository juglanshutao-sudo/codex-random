#!/usr/bin/env python3
"""Run a finite-volume heat conduction experiment, saving rerunnable CSV output."""
import argparse
import csv
import json
import math
from pathlib import Path
import shutil
import sys
import tempfile

from conduction import Wall, run

PREFIX = ['case', 'method', 'level']
METRICS = ['cells','h_max','q_reference','q_left','q_right','flux_error','abs_flux_error',
           'rel_flux_error','centre_error_K','max_balance','scaled_balance','observed_order',
           'missed_layers','q_mesh_material','material_flux_error','face_rule_flux_error']


def experiment(path, target):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema') != 'mesh-heat/1':
        raise ValueError("expected schema mesh-heat/1")
    if not isinstance(data.get('cases'), list) or not data['cases']:
        raise ValueError("supply a nonempty cases list")
    walls = [Wall.from_record(case) for case in data['cases']]
    if len({w.name for w in walls}) != len(walls):
        raise ValueError("case names must be unique")
    if target.exists():
        raise ValueError(f"output path already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix='.mesh-heat-', dir=target.parent))
    try:
        with (staging/'summary.csv').open('w', newline='') as s, (staging/'centres.csv').open('w', newline='') as c, (staging/'faces.csv').open('w', newline='') as f:
            summary, centres, faces = (csv.writer(stream, lineterminator='\n') for stream in (s,c,f))
            summary.writerow(PREFIX+METRICS)
            centres.writerow(PREFIX+['cell','x','k','temperature_K','reference_K'])
            faces.writerow(PREFIX+['face','x','conductance_per_area','flux_W_per_m2'])
            count = 0
            for wall in walls:
                previous = {}
                for level, edges in wall.meshes():
                    for method in ('arithmetic','harmonic'):
                        stats, cs, fs = run(wall,edges,method)
                        prefix = [wall.name,method,level]
                        e = stats['abs_flux_error']
                        old = previous.get(method)
                        floor = 1e-9 * max(1,abs(stats['q_reference']))
                        order = None
                        h = stats['h_max']
                        if old is not None:
                            last_error, last_h = old
                            if min(last_error,e)>floor and last_h>h:
                                order = math.log(last_error/e)/math.log(last_h/h)
                        stats['observed_order'] = order
                        summary.writerow(prefix+[stats[key] for key in METRICS])
                        centres.writerows(prefix+[i,*row] for i,row in enumerate(cs))
                        faces.writerows(prefix+[i,*row] for i,row in enumerate(fs))
                        previous[method] = (e,h)
                        count += 1
        (staging/'input.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        staging.rename(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path,help='experiment JSON (see examples/study.json)')
    parser.add_argument('--out',required=True,type=Path,help='new output directory')
    args = parser.parse_args()
    try:
        n = experiment(args.input,args.out)
    except (ValueError, KeyError, TypeError, ArithmeticError, OSError) as error:
        parser.exit(2,f'Error: {error}\n')
    print(f'{n} runs written to {args.out} (summary.csv, centres.csv, faces.csv, input.json)')


if __name__ == '__main__':
    main()
