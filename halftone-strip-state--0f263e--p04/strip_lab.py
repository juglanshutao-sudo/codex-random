"""CLI for pause/resume, matched strip diagnostics, and the preregistered study."""
import argparse
import json
from pathlib import Path

from PIL import UnidentifiedImageError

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
    args = cli.parse_args()
    try:
        if args.command=='study':
            from experiment import study
            result = study(args.out)
        elif args.command=='part':
            pixels = load_image(args.image)
            start, row = unpack_state(pixels, read_state(args.resume)) if args.resume else (0,None)
            stop = len(pixels) if args.until is None else args.until
            if args.out.resolve() == args.image.resolve() or (args.state_out and args.state_out.resolve() in {args.image.resolve(), args.out.resolve()}):
                raise ValueError('input, strip PNG and checkpoint output must be different paths')
            piece, state = scan(pixels, start, stop, row)
            save_dots(args.out, piece)
            if args.state_out:
                args.state_out.write_text(json.dumps(pack_state(pixels, stop, state),indent=2)+'\n')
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
            for mode, dots in images.items():
                dest=args.out/f'{mode}.png'
                if dest.resolve()==args.image.resolve():
                    raise ValueError('output collides with input image')
            for mode,dots in images.items():
                save_dots(args.out/f'{mode}.png', dots)
            write_csv(args.out/'profiles.csv',profiles); write_csv(args.out/'measurements.csv',report)
            result = report
        print(json.dumps(result, indent=2))
    except (ValueError, OSError, UnidentifiedImageError, KeyError, TypeError) as error:
        cli.exit(2, f'strip_lab: {error}\n')


if __name__=='__main__':
    main()
