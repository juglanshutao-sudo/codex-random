#!/usr/bin/env python3
"""Build, decode and edit the Slit Orchestra optical score."""
import argparse
import sys
from pathlib import Path
from PIL import Image
from src.reader import scan, write_wav, edit
from src.score import NAMES, draw_act

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='command',required=True)
    build = modes.add_parser('compose',help='draw the three plates and read them back to WAV')
    build.add_argument('directory',type=Path,help='new or empty output directory')
    read = modes.add_parser('read',help='scan plate files in the given order')
    read.add_argument('plates',type=Path,nargs='+')
    read.add_argument('-o','--output',type=Path,required=True)
    read.add_argument('--slit',type=int,default=3,help='odd aperture in rows (1–201)')
    draw = modes.add_parser('edit',help='save a changed copy of an actual plate')
    draw.add_argument('source',type=Path)
    draw.add_argument('operation',choices=['mute','widen','comb'])
    draw.add_argument('start',type=float)
    draw.add_argument('stop',type=float)
    draw.add_argument('-o','--output',type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.command == 'compose':
            if args.directory.exists() and any(args.directory.iterdir()):
                raise ValueError('compose into an empty or new directory')
            plates = args.directory/'plates'
            plates.mkdir(parents=True,exist_ok=True)
            paths = []
            for i,name in enumerate(NAMES):
                path = plates/(name+'.png')
                Image.fromarray(draw_act(i)).save(path,optimize=True)
                paths.append(path)
                print(path)
            output = args.directory/'slit-orchestra.wav'
            samples = scan(paths)
            write_wav(output,samples)
            print(f'{output}   {len(samples)} samples at 8000 Hz')
        elif args.command == 'read':
            if args.output.exists():
                raise ValueError('choose a new WAV output filename')
            samples = scan(args.plates,args.slit)
            write_wav(args.output,samples)
            print(f'{args.output}   {len(samples)} samples at 8000 Hz')
        else:
            edit(args.source,args.output,args.start,args.stop,args.operation)
            print(f'{args.operation} [{args.start}, {args.stop}) s → {args.output}')
    except (OSError,ValueError) as error:
        parser.exit(2,f'{parser.prog}: {error}\n')

if __name__ == '__main__':
    main()
