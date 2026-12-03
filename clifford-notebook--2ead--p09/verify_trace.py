#!/usr/bin/env python3
"""Check an exported trace against the original circuit using Pauli letters."""
import argparse
from fractions import Fraction
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

from circuit import MAX_OPERATIONS, parse, read_circuit


class Invalid(ValueError):
    pass


def insist(ok, message):
    if not ok:
        raise Invalid(message)


def matches(actual, expected, name):
    # JSON type identity matters (true must not stand for outcome 1).
    same = json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)
    insist(same, f'{name} disagrees with replay')


def product(a, b):
    phase = (1 if a[0] == b[0] else -1)
    word = []
    for x, y in zip(a[1:], b[1:]):
        if x == y:
            letter = 'I'
        elif 'I' in (x, y):
            letter = y if x == 'I' else x
        else:
            letter = next(c for c in 'XYZ' if c not in (x, y))
            phase *= 1j if x+y in ('XY', 'YZ', 'ZX') else -1j
        word.append(letter)
    insist(phase in (1, -1), 'product of supplied generators is not Hermitian')
    return ('+' if phase == 1 else '-') + ''.join(word)


def local_action(letters, index):
    out = index
    phase = 1
    for q, letter in enumerate(letters):
        bit = (index >> q) & 1
        if letter in 'XY':
            out ^= 1 << q
        if letter == 'Y':
            phase *= -1j if bit else 1j
        if letter == 'Z' and bit:
            phase = -phase
    return out, phase


def cx_index(index):
    return index ^ 2 if index & 1 else index


@lru_cache(maxsize=16)
def cx_image(pair):
    # Identify CNOT P CNOT by its action on all four computational basis kets.
    action = []
    for i in range(4):
        out, phase = local_action(pair, cx_index(i))
        action.append((cx_index(out), phase))
    for x in 'IXYZ':
        for y in 'IXYZ':
            image = x + y
            for sign in (1, -1):
                table = []
                for i in range(4):
                    out, phase = local_action(image, i)
                    table.append((out, sign * phase))
                if table == action:
                    return sign, image
    raise Invalid('unrecognized CNOT conjugation')


def gate(row, op, qs):
    chars = list(row[1:])
    q = qs[0]
    sign = 1
    if op == 'CNOT':
        target = qs[1]
        sign, pair = cx_image(chars[q]+chars[target])
        chars[q], chars[target] = pair
    else:
        table = {'H': {'I': '+I', 'X': '+Z', 'Y': '-Y', 'Z': '+X'},
                 'S': {'I': '+I', 'X': '+Y', 'Y': '-X', 'Z': '+Z'}}
        prefix, chars[q] = table[op][chars[q]]
        sign = 1 if prefix == '+' else -1
    prefix = row[0] if sign == 1 else ('-' if row[0] == '+' else '+')
    return prefix + ''.join(chars)


def projected(rows, pivot, q, outcome, obs):
    out = rows[:]
    for i, row in enumerate(rows):
        if i == pivot:
            out[i] = ('-' if outcome else '+') + obs[1:]
        elif row[q+1] in 'XY':
            out[i] = product(row, rows[pivot])
    return out


def check_witness(rows, q, proof):
    n = len(rows)
    obs = '+' + 'I'*q + 'Z' + 'I'*(n-q-1)
    insist(isinstance(proof, dict), 'missing measurement witness')
    anti = [i for i, row in enumerate(rows) if row[q+1] in 'XY']
    if anti:
        number = proof.get('row')
        insist(type(number) is int and number-1 in anti, 'invalid anticommuting generator index')
        pivot = number - 1
        matches(proof, {'kind': 'anticommutation', 'observable': obs, 'row': number,
                        'generator': rows[pivot]}, 'anticommutation witness')
        return obs, pivot, (0, 1)
    numbers = proof.get('rows')
    insist(isinstance(numbers, list) and 0 < len(numbers) <= n and
           all(type(i) is int and 1 <= i <= n for i in numbers), 'invalid product row indices')
    insist(numbers == sorted(set(numbers)), 'product rows must be unique and ordered')
    value = '+' + 'I'*n
    for i in numbers:
        value = product(value, rows[i-1])
    insist(value[1:] == obs[1:], 'witness rows do not multiply to the measured observable')
    matches(proof, {'kind': 'signed_product', 'observable': obs, 'rows': numbers,
                    'product': value}, 'signed-product witness')
    return obs, None, (int(value[0] == '-'),)


def verify(source, report):
    n, instructions = parse(source)
    insist(isinstance(report, dict), 'trace must be an object')
    path = report.get('path')
    insist(isinstance(path, str) and len(path) <= MAX_OPERATIONS and all(c in '01' for c in path),
           'invalid path')
    steps = report.get('steps')
    insist(isinstance(steps, list), 'missing step list')
    rows = ['+'+'I'*i+'Z'+'I'*(n-i-1) for i in range(n)]
    initial = rows[:]
    count = used = 0
    joint = Fraction(1)
    status = 'complete'
    for line, op, qs in instructions:
        insist(count < len(steps) and isinstance(steps[count], dict), f'line {line}: missing step')
        step = steps[count]
        count += 1
        expected = {'line': line, 'op': op, 'qubits': list(qs)}
        if op != 'M':
            rows = [gate(row, op, qs) for row in rows]
        else:
            q, = qs
            proof = step.get('witness')
            try:
                obs, pivot, choices = check_witness(rows, q, proof)
            except Invalid as error:
                raise Invalid(f'line {line}: {error}') from error
            local = Fraction(1, len(choices))
            expected.update(witness=proof, conditional={str(k): str(local) for k in choices})
            if pivot is not None and used == len(path):
                expected['joint_before'] = str(joint)
                expected['branches'] = [
                    {'choice': path + str(k), 'outcome': k, 'joint': str(joint*local),
                     'generators': projected(rows, pivot, q, k, obs)} for k in choices]
                matches(step, expected, f'line {line} fork')
                status = 'choice_required'
                break
            k = choices[0]
            if pivot is not None:
                k = int(path[used])
                used += 1
                rows = projected(rows, pivot, q, k, obs)
            joint *= local
            expected['outcome'] = k
        expected.update(joint=str(joint), generators=rows)
        matches(step, expected, f'line {line}')
    insist(count == len(steps), 'extra steps')
    insist(used == len(path), 'unused path bits')
    summary = {key: value for key, value in report.items() if key != 'steps'}
    matches(summary, {'format': 'clifford-notebook/1',
                      'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
                      'qubits': n, 'pauli_order': 'q0 first', 'initial': initial, 'status': status,
                      'path': path, 'joint': str(joint), 'generators': rows}, 'trace header or final state')
    return f'verified {count} steps | {status} | path {path or "(root)"} | joint {joint}'


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        insist(key not in obj, f'duplicate JSON key {key}')
        obj[key] = value
    return obj


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('circuit', help='original UTF-8 circuit')
    cli.add_argument('trace', help='JSON trace file, or - for stdin')
    args = cli.parse_args()
    try:
        insist((args.circuit, args.trace) != ('-', '-'), 'only one input can read stdin')
        source = read_circuit(args.circuit)
        limit = 96 * 1024 * 1024
        if args.trace == '-':
            data = sys.stdin.buffer.read(limit+1)
        else:
            with Path(args.trace).open('rb') as stream:
                data = stream.read(limit+1)
        insist(len(data) <= limit, 'trace exceeds 96 MiB')
        report = json.loads(data, object_pairs_hook=unique_keys)
        print(verify(source, report))
    except (OSError, ValueError, RecursionError) as error:
        cli.exit(2, f'invalid: {error}\n')


if __name__ == '__main__':
    main()
