from __future__ import annotations
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
import numpy as np
from .core import Config, Fluid, NUMERICAL_VERSION
from .score import make_score, validate_score, score_hash
from .render import direction_studies, render_film, verify_media, plate


def probe(output):
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    cfg=Config(nx=48,ny=27,dye_scale=1)
    sim=Fluid(cfg,make_score())
    rng=np.random.default_rng(1824)
    sim.u[:]=rng.normal(size=sim.u.shape);sim.v[:]=rng.normal(size=sim.v.shape)
    sim.enforce_boundaries()
    before=float(np.linalg.norm(sim.divergence()[sim.fluid]))
    sim.project(.02)
    after=float(np.linalg.norm(sim.divergence()[sim.fluid]))
    full=Fluid(Config(nx=96,ny=54,dye_scale=2),make_score())
    metrics=[];start=time.monotonic();peak_div=peak_flux=0.0
    for _ in range(1728):
        row=full.step()
        peak_div=max(peak_div,row['divergence_after_linf'])
        peak_flux=max(peak_flux,row['closed_face_max'])
        if full.frame%24==0:
            metrics.append(row)
    report={'protocol':'docs/design.md V0 frozen protocol','numerical_version':NUMERICAL_VERSION,'score_sha256':score_hash(full.score),
            'projection_l2_before':before,'projection_l2_after':after,'projection_ratio':after/before,
            'full_trajectory_frames':1728,'peak_divergence_linf':peak_div,
            'closed_face_max':peak_flux,
            'all_finite':True,'final_state_sha256':full.state_hash(),
            'wall_seconds':time.monotonic()-start,'per_second':metrics}
    assert after<1e-8 and after/before<1e-8
    assert report['peak_divergence_linf']<1e-8 and report['closed_face_max']==0
    output.write_text(json.dumps(report,indent=2)+'\n')
    plate(full,(960,540)).save(output.with_suffix('.png'))
    return {k:v for k,v in report.items() if k!='per_second'}


def main():
    p=argparse.ArgumentParser(description='Render and replay the 72-second silent fluid composition Tidemarks.')
    sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('make-score',help='Write an editable deterministic event recipe.')
    s.add_argument('--seed',type=int,default=1139)
    s.add_argument('--direction',choices=('seam','curtain','reef','night'),default='seam')
    s.add_argument('--output',type=Path,default=Path('recipes/tidal-seam.json'))
    s=sub.add_parser('probe',help='Run projection and full-duration low-resolution stability probes.')
    s.add_argument('--output',type=Path,default=Path('evidence/v0-probe.json'))
    s=sub.add_parser('directions',help='Render four different actual fluid composition studies.')
    s.add_argument('--output',type=Path,default=Path('outputs/directions'))
    s=sub.add_parser('render',help='Create the complete 72-second movie, prints and checkpoints.')
    s.add_argument('--recipe',type=Path,default=Path('recipes/tidal-seam.json'))
    s.add_argument('--output',type=Path,default=Path('outputs/master'))
    s.add_argument('--preview',action='store_true',help='Same 72-second score at smaller simulation/video resolution.')
    s.add_argument('--segment-budget',type=int,help='Close at most this many new 12-second segments, then return pending; repeat to finish.')
    s.add_argument('--recover-state',type=Path,help='An exact matching checkpoint to use at its segment boundary.')
    s=sub.add_parser('resume',help='Continue an existing checkpoint and save a fresh checkpoint.')
    s.add_argument('--checkpoint',type=Path,required=True)
    s.add_argument('--frames',type=int,required=True)
    s.add_argument('--output',type=Path,required=True)
    s=sub.add_parser('verify-media',help='Probe metadata, decode every video frame, and verify print images.')
    s.add_argument('--output',type=Path,default=Path('outputs/master'))
    s=sub.add_parser('transport-probe',help='Run the independent analytic scalar transport comparison.')
    s.add_argument('--output',type=Path,default=Path('evidence/v3/analytic-translation'))
    s=sub.add_parser('compare-transport',help='Render the full 72-second common-flow scalar comparison.')
    s.add_argument('--study',type=Path,default=Path('recipes/transport-study-v3.json'))
    s.add_argument('--recipe',type=Path,default=Path('recipes/tidal-seam.json'))
    s.add_argument('--output',type=Path,default=Path('outputs/v3'))
    s.add_argument('--segment-budget',type=int)
    s=sub.add_parser('resume-pair',help='Continue both physical fields and the bound mass ledger from a saved pair.')
    s.add_argument('--checkpoint',type=Path,required=True)
    s.add_argument('--frames',type=int,required=True)
    s.add_argument('--output',type=Path,required=True)
    s=sub.add_parser('verify-comparison',help='Count/decode the full comparison and extract actual encoded frames.')
    s.add_argument('--output',type=Path,default=Path('outputs/v3'))
    args=p.parse_args()
    try:
        if args.command=='make-score':
            args.output.parent.mkdir(parents=True,exist_ok=True)
            args.output.write_text(json.dumps(make_score(args.seed,args.direction),ensure_ascii=False,indent=2)+'\n')
            result={'recipe':str(args.output)}
        elif args.command=='probe':
            result=probe(args.output)
        elif args.command=='directions':
            result={'sheet':str(direction_studies(args.output))}
        elif args.command=='render':
            recipe=validate_score(json.loads(args.recipe.read_text()))
            result=render_film(recipe,args.output,
                config=Config(nx=128,ny=72,dye_scale=2) if args.preview else None,
                size=(960,540) if args.preview else (1920,1080),
                segment_budget=args.segment_budget,recovery_checkpoint=args.recover_state)
        elif args.command=='resume':
            if args.frames<0:
                raise ValueError('--frames must be nonnegative.')
            sim=Fluid.load(args.checkpoint)
            if sim.frame+args.frames>1728:
                raise ValueError('Resume would exceed the score end at frame 1728.')
            for _ in range(args.frames):sim.step()
            sim.save(args.output)
            result={'frame':sim.frame,'state_sha256':sim.state_hash(),'checkpoint':str(args.output),
                    'migration':sim.checkpoint_origin}
        elif args.command=='transport-probe':
            from .transport_probe import run_probe
            result=run_probe(args.output)
        elif args.command=='compare-transport':
            from .comparison_render import render_comparison
            result=render_comparison(json.loads(args.study.read_text()),validate_score(json.loads(args.recipe.read_text())),args.output,args.segment_budget)
        elif args.command=='resume-pair':
            from .comparison import Pair
            if args.frames<0:raise ValueError('--frames must be nonnegative.')
            pair=Pair.load(args.checkpoint)
            if pair.frame+args.frames>1728:raise ValueError('Resume would exceed frame 1728.')
            before=pair.physical_hash()
            for _ in range(args.frames):pair.step()
            pair.save(args.output)
            result={'frame':pair.frame,'initial_physical_sha256':before,'physical_sha256':pair.physical_hash(),'complete_envelope_sha256':pair.state_hash(),'checkpoint':str(args.output)}
        elif args.command=='verify-comparison':
            from .comparison_render import verify_comparison
            result=verify_comparison(args.output)
        else:
            result=verify_media(args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,RuntimeError,OSError,KeyError,AssertionError) as e:
        p.exit(2,f'tidal: {type(e).__name__}: {e}\n')

if __name__=='__main__':main()
