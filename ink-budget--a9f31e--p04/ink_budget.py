"""Reproduce a halftone study or render a photograph to a 1-bit PNG."""
import argparse
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from PIL import Image

from halftone import METHODS, binarize, load_target, write_binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    render = sub.add_parser('render', help='write a new 1-bit PNG')
    render.add_argument('input', type=Path)
    render.add_argument('output', type=Path)
    render.add_argument('--method', choices=METHODS, default='serpentine')
    render.add_argument('--width', type=int, help='target pixels, preserve aspect ratio (default: native)')
    render.add_argument('--phase', type=int, nargs=2, default=(0, 0), metavar=('X','Y'), help='Bayer screen offset in pixels')
    study = sub.add_parser('study', help='generate images, CSV tables and a proof sheet')
    study.add_argument('--out', type=Path, required=True, help='new or empty output directory')
    study.add_argument('--size', type=int, default=192, help='target width, multiple of 8 from 32 to 512')
    args = parser.parse_args()
    try:
        if args.action == 'study':
            from experiment import run
            if not (32 <= args.size <= 512 and args.size % 8 == 0):
                raise ValueError('--size must be a multiple of 8 from 32 to 512')
            if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
                raise ValueError('--out must be a new or empty directory')
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=args.out.parent) as tmp:
                stage = Path(tmp) / 'output'
                stage.mkdir()
                run(stage, args.size)
                stage.rename(args.out)
            print(f'Wrote {args.out}/plate.png and tables to {args.out}')
        else:
            if args.width is not None and args.width < 1:
                raise ValueError('--width must be positive')
            if args.method != 'bayer' and any(args.phase):
                raise ValueError('--phase only affects --method bayer')
            if args.output.suffix.lower() != '.png':
                raise ValueError('output must end in .png')
            if args.output.exists():
                raise ValueError('output exists; choose a new PNG filename')
            source = load_target(args.input, args.width)
            result = binarize(source, args.method, args.phase)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=args.output.parent) as tmp:
                write_binary(tmp.name, result)
                os.link(tmp.name, args.output)
            print(f'{result.shape[1]} x {result.shape[0]}, {result.mean():.6f} ink coverage: {args.output}')
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        parser.exit(2, f'ink-budget: {exc}\n')


if __name__ == '__main__':
    main()
