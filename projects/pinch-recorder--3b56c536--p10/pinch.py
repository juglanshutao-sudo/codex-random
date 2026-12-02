#!/usr/bin/env python3
"""Render an offline SVG groove proof and inspect neighboring PCM windows."""
import argparse
import csv
import hashlib
import io
import json
import sys
import wave
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path

from bundle import publish
from groove import Settings, build, load_pcm
from microscope import inspect, render_scope
from plate import render

def fraction_arg(value):
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError('expected a decimal or a fraction with a nonzero denominator') from exc


def arguments():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    p.add_argument('input',type=Path,help="mono integer PCM WAV")
    p.add_argument('--out',required=True,type=Path,help="directory for the SVG plates, JSON report and sector CSV")
    p.add_argument('--inspect-at',type=fraction_arg,metavar='SECONDS',help='inspect signed PCM land at this source time')
    p.add_argument('--neighbor',choices=['auto','previous','next'],default='auto',help='turn to pair with the source-time cue')
    p.add_argument('--rpm',type=fraction_arg,default=Settings.rpm,help="rotations per minute, decimal or fraction")
    p.add_argument('--sectors',type=int,default=Settings.sectors,help="angular divisions per turn")
    for flag,info in [('half_width','unmodulated groove half-width'),('scale','radial displacement per full-scale sample'),
                      ('target','requested radial land'),('fixed','comparison pitch per turn'),
                      ('pmin','minimum adaptive pitch per turn'),('pmax','maximum adaptive pitch per turn'),
                      ('outer','starting centerline radius'),('band','available centerline travel')]:
        p.add_argument('--'+flag.replace('_','-'),type=float,default=getattr(Settings,flag),help=info+" in µm")
    return p.parse_args()

def main():
    args = arguments()
    try:
        settings = Settings(**{k:getattr(args,k) for k in Settings.__dataclass_fields__})
        settings.validate()
        pcm,rate,full_scale = load_pcm(args.input)
        report,bins,rows = build(pcm,rate,full_scale,settings)
        with args.input.open('rb') as stream:
            digest = hashlib.file_digest(stream,'sha256').hexdigest()
        report.update(source=args.input.name, sha256=digest,
                      settings={**asdict(settings),'rpm':str(settings.rpm)},model='held-pcm-radial-envelope-v1',
                      index_convention='zero-based turns and sectors, exclusive frame_stop; drawing labels one-based')
        scope,traces=inspect(pcm,rate,full_scale,settings,report,rows,args.inspect_at,args.neighbor)
        report['inspection']=scope
        cols=['outer_turn','inner_turn','sector','phase_start','phase_end']
        for side in ['outer','inner']:
            cols.extend(f'{side}_{key}' for key in ['start_s','end_s','frame_start','frame_stop','peak','half_um'])
        cols+=['fixed_center_min_um','fixed_land_um','adaptive_center_min_um','adaptive_land_um']
        csvout=io.StringIO()
        writer=csv.DictWriter(csvout,cols,lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        files={'proof.svg':render(report,bins,rows,settings),'report.json':json.dumps(report,indent=2)+'\n',
               'sectors.csv':csvout.getvalue(), 'microscope.svg':render_scope(report,settings,scope,traces)}
        if any((args.out/name).resolve()==args.input.resolve() for name in files):
            raise ValueError("input overlaps an output filename")
        publish(args.out,files)
        for name,v in report['layouts'].items():
            print(f"{name:8}  {v['used_um']:.1f} µm radial travel  |  {v['deficit_cells']} below-target cells  |  {v['band_shortfall_um']:.1f} µm over budget")
    except (ValueError,OSError,wave.Error,EOFError,OverflowError) as exc:
        print(f"pinch: {exc or 'unreadable input'}",file=sys.stderr)
        return 2
    return 0
if __name__ == '__main__':
    sys.exit(main())
