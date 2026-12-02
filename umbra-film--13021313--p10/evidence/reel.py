"""Produce blind re-view prints from real encoded frames."""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageOps
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from render import ROOT, grab


def make_strip(movie, times, dest, gray=False):
    width, height = (224,126) if gray else (268,151)
    out = Image.new('RGB',(len(times)*(width+4)-4,height),'#f5efdf')
    for index,when in enumerate(times):
        frame=grab(movie,when)
        if gray:
            frame=ImageOps.grayscale(frame).convert('RGB')
        out.paste(frame.resize((width,height),Image.Resampling.LANCZOS),(index*(width+4),0))
    out.save(dest,quality=93)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('version',choices=['v2','v3'])
    p.add_argument('--movie',type=Path,default=ROOT/'film/under-one-red-roof.mp4')
    args=p.parse_args()
    make_strip(args.movie,[5.85,6.2,6.55,6.85,7.4],ROOT/f'evidence/{args.version}-flight.jpg')
    make_strip(args.movie,[2.8,10.2],ROOT/f'evidence/{args.version}-seasons.jpg',True)
