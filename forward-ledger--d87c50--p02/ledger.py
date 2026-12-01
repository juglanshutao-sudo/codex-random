"""Command line entry point for Forward Ledger."""
import argparse
import json
from pathlib import Path
from experiment import run
from forward import Model, METHODS, LAYOUTS, forward, decimal_log, ZERO


def main():
    parser = argparse.ArgumentParser(description='Compare discrete HMM forward likelihoods')
    sub = parser.add_subparsers(dest='command', required=True)
    evaluate = sub.add_parser('evaluate', help='apply all three recurrences to a model')
    evaluate.add_argument('model', type=Path)
    evaluate.add_argument('--symbols', required=True, help='comma-separated indices, e.g. 0,1,1,0')
    evaluate.add_argument('--length', type=int, help='repeat and truncate the supplied pattern')
    evaluate.add_argument('--precision', type=int, default=80,
                          help='significant digits in the independent Decimal reference (default 80)')
    evaluate.add_argument('--layout', choices=LAYOUTS, default='nonzero')
    bench = sub.add_parser('experiment', help='recreate all preregistered measurements')
    bench.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'experiment':
            value = run(args.out)
        else:
            model = Model.load(args.model)
            seq = [int(s) for s in args.symbols.split(',')] if args.symbols.strip() else []
            model.check(seq)
            if args.length is not None:
                if args.length < 0 or (args.length and not seq):
                    raise ValueError('length must be nonnegative and a nonempty pattern is needed for positive length')
                seq = [seq[i % len(seq)] for i in range(args.length)]
            if args.precision < 2:
                raise ValueError('reference precision must be at least 2 digits')
            ref = decimal_log(model, seq, args.precision)
            value = dict(length=len(seq), reference_digits=args.precision, reference_log=None if ref == ZERO else ref,
                         reference_zero=ref == ZERO, layout=args.layout,
                         methods={m: forward(model, seq, m, args.layout).as_json() for m in METHODS})
        print(json.dumps(value, indent=2, allow_nan=False))
    except (ValueError, OSError) as err:
        parser.exit(2, f'{parser.prog}: {err}\n')


if __name__ == '__main__':
    main()
