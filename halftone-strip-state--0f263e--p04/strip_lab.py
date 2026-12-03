"""CLI for pause/resume, matched strip diagnostics, and the preregistered study."""
import argparse
import json
from pathlib import Path

from PIL import UnidentifiedImageError

from safe_outputs import output_group
from raster import boundaries, load_image, pack_state, read_state, save_dots, scan, strips, unpack_state


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command', required=True)
    run = commands.add_parser('study', help='recreate the locked experiment and its evidence')
    run.add_argument('--out', required=True, type=Path)
    part = commands.add_parser('part', help='render [next_row, until) in absolute raster order')
    part.add_argument('image', type=Path); part.add_argument('--out', required=True, type=Path)
    part.add_argument('--resume', type=Path); part.add_argument('--until', type=int)
    part.add_argument('--state-out', type=Path)
    compare = commands.add_parser('compare', help='measure reset versus carry on your grayscale image')
    compare.add_argument('image', type=Path); compare.add_argument('--height', type=int, default=16)
    compare.add_argument('--phase', type=int, default=0); compare.add_argument('--out', type=Path, required=True)
    stream = commands.add_parser('stream', help='read a P5 grayscale image by row blocks and write a P4 print strip')
    stream.add_argument('image', type=Path); stream.add_argument('--out', type=Path, required=True)
    stream.add_argument('--resume', type=Path); stream.add_argument('--until', type=int)
    stream.add_argument('--state-out', type=Path); stream.add_argument('--block-rows', type=int, default=32)
    args = cli.parse_args()
    try:
        if args.command=='study':
            from experiment import study
            result = study(args.out)
        elif args.command=='stream':
            from streaming import render
            result = render(args.image,args.out,args.resume,args.until,args.state_out,args.block_rows)
        elif args.command=='part':
            pixels = load_image(args.image)
            start, row = unpack_state(pixels, read_state(args.resume)) if args.resume else (0,None)
            stop = len(pixels) if args.until is None else args.until
            with output_group([args.image,args.resume], [args.out,args.state_out]) as dest:
                piece, state = scan(pixels, start, stop, row)
                save_dots(dest[args.out], piece)
                if args.state_out:
                    dest[args.state_out].write_text(json.dumps(pack_state(pixels, stop, state),indent=2)+'\n')
            result = dict(first_row=start, end_exclusive=stop, rows=len(piece))
        else:
            from experiment import measured, write_csv
            import numpy as np
            pixels = load_image(args.image); seams = boundaries(len(pixels),args.height,args.phase)
            base, _ = scan(pixels,0,len(pixels)); report, profiles, images = [], [], {}
            for mode in ('carry','reset'):
                dots = strips(pixels,args.height,args.phase,mode)
                metrics, profile = measured(pixels,dots,seams,args.height)
                report.append(dict(mode=mode, unequal_pixels=int(np.count_nonzero(dots!=base)), **metrics))
                profiles.extend(dict(mode=mode, **point) for point in profile); images[mode]=dots
            args.out.mkdir(exist_ok=True, parents=True)
            paths = [args.out/name for name in ('carry.png','reset.png','profiles.csv','measurements.csv')]
            with output_group([args.image], paths) as dest:
                for mode,dots in images.items():
                    save_dots(dest[args.out/f'{mode}.png'], dots)
                # signed_mean is absolute output-minus-target; this is the paired change.
                for row in report:
                    row['signed_change_from_carry'] = row['signed_mean'] - report[0]['signed_mean']
                write_csv(dest[args.out/'profiles.csv'],profiles)
                write_csv(dest[args.out/'measurements.csv'],report)
            result = report
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, UnidentifiedImageError, KeyError, TypeError) as error:
        cli.exit(2, f'strip_lab: {error}\n')


if __name__=='__main__':
    main()
