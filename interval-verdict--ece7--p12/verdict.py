"""Evaluate an interval network read from JSON."""
import argparse
import sys
from itertools import combinations
from jsonio import emit, load

from model import search, verify_witness
from network import closure, ordered, validate


def main():
    parser = argparse.ArgumentParser(description='时段语法 · Allen interval network checker')
    parser.add_argument('network', help='UTF-8 JSON network file, or - for stdin')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--propagate-only', action='store_true', help='compute path closure only')
    group.add_argument('--check-witness', metavar='REPORT', help='check the witness in a saved report')
    parser.add_argument('--budget', type=int, default=10000, help='maximum exact-search nodes (default 10000)')
    args = parser.parse_args()
    try:
        if args.budget < 0:
            raise ValueError('budget must be non-negative')
        names, constraints = validate(load(args.network))
        if args.check_witness is not None:
            if not args.check_witness:
                raise ValueError('empty report path')
            if args.network == args.check_witness == '-':
                raise ValueError('network and report cannot both consume stdin')
            report = load(args.check_witness)
            if not isinstance(report, dict) or 'witness' not in report:
                raise ValueError('report requires a witness object')
            failures = verify_witness(names, constraints, report['witness'])
            output = {'valid':not failures, 'checked':len(constraints), 'violations':failures}
            status = int(bool(failures))
        else:
            matrix, trace, consistent = closure(names, constraints)
            output = {'local':'path_consistent' if consistent else 'inconsistent', 'trace':trace}
            if not consistent:
                output.update({'global':'unsatisfiable','reason':'empty_relation'})
            else:
                output['pairs'] = [{'left':names[a],'right':names[b],'allow':ordered(matrix[a][b])}
                                   for a,b in combinations(range(len(names)),2)]
                if args.propagate_only:
                    output['global'] = 'not_checked'
                else:
                    output.update(search(names, constraints, matrix, args.budget))
                    if 'witness' in output and verify_witness(names, constraints, output['witness']):
                        raise RuntimeError('internal witness verification failed')
            status = {'unsatisfiable':1,'unknown':3}.get(output['global'], 0)
    except (ValueError, OSError, RecursionError) as error:
        print(f'input: {error}', file=sys.stderr)
        return 2
    emit(output)
    return status


if __name__ == '__main__':
    sys.exit(main())
