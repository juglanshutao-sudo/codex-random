"""Regenerate a chosen latent sample from a study settings file."""
import argparse
import json
from pathlib import Path
from study import LAWS, MODES, generate, limits_for, sample_csv, truth

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("settings",type=Path)
parser.add_argument("--law",choices=LAWS,required=True)
parser.add_argument("--mode",choices=MODES,required=True)
parser.add_argument("--n",type=int,required=True)
parser.add_argument("--rep",type=int,required=True)
parser.add_argument("--out",type=Path,required=True)
args=parser.parse_args()
settings=json.loads(args.settings.read_text())
if args.n not in settings['n'] or not 0<=args.rep<settings['reps']:
    parser.error('sample size or replicate outside the saved study')
x,u=generate(settings['seed'],args.law,args.n,args.rep,settings['sigma'])
limits=limits_for(args.mode,x,u,settings['levels2'],settings['levels3'],
                  truth(args.law,.5,settings['sigma']))
sample_csv(args.out,x,limits)
