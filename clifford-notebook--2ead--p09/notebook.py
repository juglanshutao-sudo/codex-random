#!/usr/bin/env python3
"""Explore an exact Clifford measurement branch, replaying from |0...0>."""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

from stabilizer import State

MAX_BYTES = 262144
MAX_QUBITS = 64
MAX_OPERATIONS = 4096


def parse(source):
    n = None
    ops = []
    for line, raw in enumerate(source.splitlines(), 1):
        words = raw.partition('#')[0].upper().split()
        if not words:
            continue
        op, *args = words
        if n is None:
            if op != 'QUBITS' or len(args) != 1 or not args[0].isascii() or not args[0].isdecimal():
                raise ValueError(f'line {line}: expected QUBITS <count>')
            n = int(args[0])
            if not 1 <= n <= MAX_QUBITS:
                raise ValueError(f'line {line}: qubit count must be 1..{MAX_QUBITS}')
            continue
        arity = {'H': 1, 'S': 1, 'CNOT': 2, 'M': 1}
        if op not in arity or len(args) != arity[op]:
            raise ValueError(f'line {line}: expected H q, S q, CNOT control target, or M q')
        if not all(a.isascii() and a.isdecimal() and len(a) <= 5 for a in args):
            raise ValueError(f'line {line}: qubit index must be a nonnegative integer')
        qs = tuple(map(int, args))
        if any(q >= n for q in qs):
            raise ValueError(f'line {line}: qubit index must be 0..{n-1}')
        if op == 'CNOT' and qs[0] == qs[1]:
            raise ValueError(f'line {line}: control and target must differ')
        ops.append((line, op, qs))
        if len(ops) > MAX_OPERATIONS:
            raise ValueError(f'line {line}: limit is {MAX_OPERATIONS} operations')
    if n is None:
        raise ValueError('missing QUBITS header')
    return n, ops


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
    report = {'qubits': n, 'pauli_order': 'q0 first', 'initial': labels(state),
              'steps': steps, 'status': 'complete'}
    for line, op, qs in ops:
        step = {'line': line, 'op': op, 'qubits': list(qs)}
        if op != 'M':
            state.gate(op, *qs)
        else:
            q, = qs
            options = state.measure_options(q)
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
        if args.circuit == '-':
            data = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.circuit).open('rb') as stream:
                data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError(f'input exceeds {MAX_BYTES} bytes')
        report = replay(data.decode('utf-8'), args.choose)
    except (OSError, ValueError) as error:
        parser.exit(2, f'error: {error}\n')
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        render(report)


if __name__ == '__main__':
    main()
