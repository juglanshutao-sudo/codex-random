"""检查 C3D 缺帧，导出逐帧依据及选择的刚体轨迹补丁。"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from rigid import Rig, read_trial


def window(text):
    try:
        start,end = map(int,text.split(':'))
        if start > end:
            raise ValueError()
        return start,end
    except ValueError:
        raise argparse.ArgumentTypeError('Use FIRST:LAST, both inclusive')


def trc(path, trial, xyz):
    """Frame numbers are C3D indices; time is seconds after first sample."""
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['PathFileType','4','(X/Y/Z)',path.name])
        w.writerow('DataRate CameraRate NumFrames NumMarkers Units OrigDataRate OrigDataStartFrame OrigNumFrames'.split())
        w.writerow([trial.hz,trial.hz,len(xyz),len(trial.labels),'mm',trial.hz,trial.first,len(xyz)])
        w.writerow(['Frame#','Time',*[v for label in trial.labels for v in (label,'','')]])
        w.writerow(['','',*[f'{axis}{i}' for i in range(1,len(trial.labels)+1) for axis in 'XYZ']])
        w.writerow([])
        for i,row in enumerate(xyz):
            w.writerow([i+trial.first,i/trial.hz,*[repr(float(v)) if np.isfinite(v) else '' for v in row.flat]])


def save(args, trial, target, donors, gaps, dest):
    first = trial.first
    limits = lambda g:(g['lo']+first,g['hi']+first-1)
    selected = set(args.select)
    eligible = {limits(g) for g in gaps if not g['reasons']}
    if selected-eligible:
        raise ValueError(f'Unknown or refused selection {sorted(selected-eligible)}. Eligible: {sorted(eligible)}')
    report=[]
    repaired=trial.xyz.copy()
    with (dest/'patch.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('target,frame,gap_first,gap_last,decision,selected,x_mm,y_mm,z_mm,donors,edge_drift_mm,holdout_n,holdout_p95_mm,left_n,left_p95_mm,right_n,right_p95_mm,reasons'.split(','))
        for g in gaps:
            a,b=limits(g)
            chosen=(a,b) in selected
            status='refused' if g['reasons'] else 'eligible'
            entry=dict(first=a,last=b,status=status,selected=chosen,reasons=g['reasons'],holdout_n=g['n'],holdout_p95_mm=g['p95'])
            entry['holdout'] = g['sides']
            entry['paired_replay'] = {}
            for side,probe in g['probes'].items():
                info = dict(probe)
                info['first'] = info.pop('start') + first
                info['last'] = info.pop('stop') + first - 1
                entry['paired_replay'][side] = info
            report.append(entry)
            left,right = g['sides']['left'],g['sides']['right']
            for i,p,n,d in g['frames']:
                if chosen:
                    repaired[i,target] = p
                writer.writerow([args.target,i+first,a,b,status,chosen,*(p if p is not None else ['']*3),n,d,g['n'],g['p95'],left['n'],left['p95_mm'],right['n'],right['p95_mm'],'|'.join(g['reasons'])])
    with (dest/'comparison.csv').open('w',newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['gap_first','gap_last','side','probe_first','probe_last','compared_frames','rigid_rmse_mm','linear_rmse_mm','unavailable_reason'])
        for row in report:
            for side,probe in row['paired_replay'].items():
                writer.writerow([row['first'],row['last'],side,probe['first'],probe['last'],probe.get('n',0),
                                 probe.get('rigid_rmse_mm'),probe.get('linear_rmse_mm'),probe['reason']])
    metadata=dict(source=args.input.name,source_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),
                  target=args.target,donors=args.donors,calibration=args.cal,tolerance_mm=args.tol,
                  first_frame=first,rate_hz=trial.hz,units='mm',policy='bilateral_v2',
                  min_checks_per_side=5,side_window_frames=15,gaps=report)
    (dest/'review.json').write_text(json.dumps(metadata,indent=2,ensure_ascii=False)+'\n')
    (dest/'refused.json').write_text(json.dumps([r for r in report if r['status']=='refused'],indent=2)+'\n')
    trc(dest/'selected.trc',trial,repaired)
    from report_plot import plot
    plot(dest,trial,target,gaps,report,args.tol,args.cal)
    for row in report:
        why=', '.join(row['reasons'])
        sides='  '.join(f"{name} n={d['n']} P95={round(d['p95_mm'],2) if d['n'] else '—'}" for name,d in row['holdout'].items())
        print(f"{row['first']:6d}–{row['last']:<6d}  {row['status']:<9} {'selected' if row['selected'] else ''} {why}  {sides}")
    if not gaps:
        print('No missing target frames.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('--list',action='store_true',help='List labels, frame range and missing counts')
    p.add_argument('--target')
    p.add_argument('--donors',nargs='+')
    p.add_argument('--cal',type=window,metavar='FIRST:LAST')
    p.add_argument('--tol',type=float,default=8.,metavar='MM')
    p.add_argument('--select',type=window,action='append',default=[],help='Apply this exact eligible interval, repeatable')
    p.add_argument('--out',type=Path,help='Create a new output directory')
    args=p.parse_args()
    try:
        if not args.input.is_file():
            raise ValueError(f'Input file missing: {args.input}')
        trial=read_trial(args.input)
        if args.list:
            print(f'{trial.first}:{trial.first+len(trial.xyz)-1}  {trial.hz:g} Hz  mm')
            for i,label in enumerate(trial.labels):
                print(f'{label:<20} {np.isnan(trial.xyz[:,i,0]).sum():5} missing')
            return
        if not all([args.target,args.donors,args.cal,args.out]):
            raise ValueError('Provide --target --donors --cal --out, or use --list')
        target=trial.labels.index(args.target)
        donors=[trial.labels.index(label) for label in args.donors]
        cal=(args.cal[0]-trial.first,args.cal[1]-trial.first+1)
        gaps=Rig(trial.xyz,target,donors,cal).review(args.tol)
        dest=args.out
        if dest.exists():
            raise ValueError('Output already exists. Choose a new directory.')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as tmp:
            stage=Path(tmp)
            save(args,trial,target,donors,gaps,stage)
            dest.mkdir()
            try:
                for file in stage.iterdir():
                    file.rename(dest/file.name)
            except OSError:
                shutil.rmtree(dest)
                raise
    except (OSError,ValueError,RuntimeError,KeyError,IndexError) as e:
        p.exit(2,f'error: {e}\n')

if __name__=='__main__':
    main()
