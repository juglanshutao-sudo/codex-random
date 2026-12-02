"""Command-line interface for Abel Rim."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from abel import Inversion, grid, make_shell, noise_vector, rmse
from study import write_study


def read_projection(path, radius):
    with Path(path).open(encoding='utf-8') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {'radius','projection'} <= set(reader.fieldnames):
            raise ValueError("CSV needs radius,projection columns")
        rows = list(reader)
    _, centers = grid(len(rows), radius)
    actual = [float(row['radius']) for row in rows]
    if not np.allclose(actual, centers, rtol=1e-7, atol=1e-9*radius):
        raise ValueError("radii must be ascending midpoints of uniform annuli inside --radius")
    y = np.array([float(row['projection']) for row in rows])
    return y


def write_columns(path, columns):
    with Path(path).open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(columns)
        writer.writerows(zip(*columns.values()))


def main():
    cli = argparse.ArgumentParser(description='Invert axisymmetric full-chord line integrals.')
    sub = cli.add_subparsers(dest='command', required=True)
    measured = sub.add_parser('invert', help='reconstruct a measured radial projection')
    measured.add_argument('input')
    measured.add_argument('output')
    measured.add_argument('--radius', type=float, default=1.0, help='outer support radius')
    measured.add_argument('--lambda', dest='lam', type=float, default=0.06)
    synth = sub.add_parser('synth', help='generate known shells on unit support')
    synth.add_argument('output')
    synth.add_argument('--cells', type=int, default=32)
    synth.add_argument('--width', type=float, default=0.65, help='Gaussian sigma in grid cells')
    synth.add_argument('--separation', type=int, default=4, help='0 for one shell')
    synth.add_argument('--noise', type=float, default=0.01, help='SD as fraction of peak projection')
    synth.add_argument('--seed', type=int, default=0)
    study = sub.add_parser('study', help='run every condition in protocol.json')
    study.add_argument('directory')
    args = cli.parse_args()
    try:
        if args.command == 'study':
            print(json.dumps(write_study(args.directory), indent=2))
        elif args.command == 'synth':
            if args.seed < 0 or not np.isfinite(args.noise) or args.noise < 0:
                raise ValueError("noise and seed must be finite and nonnegative")
            shell = make_shell(args.cells, args.width, args.separation)
            _, r = grid(args.cells)
            y = shell.clean + args.noise * max(shell.clean) * noise_vector(args.cells, args.seed)
            write_columns(args.output, dict(radius=r, projection=y, clean=shell.clean, truth=shell.truth))
        else:
            y = read_projection(args.input, args.radius)
            model = Inversion(len(y), args.radius, [args.lam])
            x = model.solve(y, args.lam)
            fitted = model.a @ x
            write_columns(args.output, dict(radius=model.rays, density=x, projection=y,
                                            backprojection=fitted, residual=fitted-y))
            print(json.dumps(dict(cells=len(y), normalized_lambda=args.lam,
                      effective_penalty=model.penalties[args.lam], residual_rms=rmse(fitted, y),
                      rms_noise_gain=model.noise_gain(args.lam))))
    except (ValueError, OSError, TypeError, np.linalg.LinAlgError) as exc:
        cli.exit(2, f'error: {exc}\n')


if __name__ == '__main__':
    main()
