#!/usr/bin/env python3
"""Explore an exact Clifford measurement branch, replaying from |0...0>."""
import argparse
import json
import hashlib
from fractions import Fraction
from circuit import MAX_OPERATIONS, parse, read_circuit

from stabilizer import State

def labels(state):
    return [row.label(state.n) for row in state.rows]


def replay(source, choices=''):
    n, ops = parse(source)
    if len(choices) > MAX_OPERATIONS or any(c not in '01' for c in choices):
        raise ValueError('choices must be a bit string with one bit per random measurement')
    state = State(n)
    used = 0
    probability = Fraction(1)
    steps = []
    report = {'format': 'clifford-notebook/1',
              'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest(),
              'qubits': n, 'pauli_order': 'q0 first', 'initial': labels(state),
              'steps': steps, 'status': 'complete'}
    for line, op, qs in ops:
        step = {'line': line, 'op': op, 'qubits': list(qs)}
        if op != 'M':
            state.gate(op, *qs)
        else:
            q, = qs
            options, step['witness'] = state.measurement(q)
            local = Fraction(1, len(options))
            step['conditional'] = {str(k): str(local) for k in options}
            if len(options) == 2 and used == len(choices):
                report['status'] = 'choice_required'
                children = []
                before = state.rows[:]
                for outcome in options:
                    state.rows = before[:]
                    state.select(q, outcome)
                    children.append({'choice': choices + str(outcome), 'outcome': outcome,
                                     'joint': str(probability * local), 'generators': labels(state)})
                state.rows = before
                step['branches'] = children
                step['joint_before'] = str(probability)
                steps.append(step)
                break
            outcome = options[0]
            if len(options) == 2:
                outcome = int(choices[used])
                used += 1
            state.select(q, outcome)
            probability *= local
            step['outcome'] = outcome
        step.update(joint=str(probability), generators=labels(state))
        steps.append(step)
    if used != len(choices):
        raise ValueError(f'line {ops[-1][0] if ops else 1}: path has {len(choices)-used} extra choice bit(s); '
                         f'only {used} random measurement(s) visited')
    report.update(path=choices[:used], joint=str(probability), generators=labels(state))
    return report


def render(report):
    print(f"Qubits {report['qubits']} | Pauli strings read q0 first")
    print('initial  ' + ' '.join(report['initial']))
    for step in report['steps']:
        instr = ' '.join([step['op'], *map(str, step['qubits'])])
        title = f"L{step['line']:>3}  {instr:<12}"
        if step['op'] == 'M':
            distribution = ', '.join(f"P({k})={p}" for k, p in step['conditional'].items())
            print(f'{title}{distribution}')
            witness = step['witness']
            if witness['kind'] == 'signed_product':
                factors = ' × '.join(f'g{i}' for i in witness['rows'])
                print(f"      pre-measurement: {factors} = {witness['product']}")
            else:
                print(f"      pre-measurement: g{witness['row']} = {witness['generator']} "
                      f"anticommutes with {witness['observable']}")
            if 'branches' in step:
                for child in step['branches']:
                    print(f"      --choose {child['choice']}  outcome {child['outcome']}  "
                          f"joint {child['joint']}  {' '.join(child['generators'])}")
                continue
            title = f"      outcome {step['outcome']}   "
        print(f"{title}joint {step['joint']}  {' '.join(step['generators'])}")
    print(f"{report['status']} | path {report['path'] or '(root)'} | joint {report['joint']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('circuit', help='UTF-8 circuit file, or - for stdin')
    parser.add_argument('--choose', default='', metavar='BITS', help='one bit per random measurement')
    parser.add_argument('--json', action='store_true', help='emit machine-readable trace')
    args = parser.parse_args()
    try:
        report = replay(read_circuit(args.circuit), args.choose)
    except (OSError, ValueError) as error:
        parser.exit(2, f'error: {error}\n')
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        render(report)


if __name__ == '__main__':
    main()
