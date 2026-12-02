#!/usr/bin/env python3
"""Propose exact local root certificates for a sparse real rational system."""
import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
import os
from tempfile import NamedTemporaryFile

from replay import decode, derive, fingerprint, number, read_json, replay


def evaluate(poly, x, j=None):
    total = Q(0)
    for exps, coeff in poly.items():
        if j is not None:
            if exps[j] == 0:
                continue
            coeff *= exps[j]
        for k, power in enumerate(exps):
            coeff *= x[k] ** (power - (j == k))
        total += coeff
    return total


def inverse(matrix):
    n = len(matrix)
    rows = [list(row) + [Q(k == i) for k in range(n)] for i, row in enumerate(matrix)]
    for i in range(n):
        pivot = next((j for j in range(i, n) if rows[j][i]), None)
        if pivot is None:
            return None
        rows[i], rows[pivot] = rows[pivot], rows[i]
        rows[i] = [a/rows[i][i] for a in rows[i]]
        for j in range(n):
            if j != i:
                factor = rows[j][i]
                rows[j] = [a - factor*b for a, b in zip(rows[j], rows[i])]
    return [r[n:] for r in rows]


def candidate(system, seed, neighborhood, bits, steps, form):
    n, scale = len(system), 2**bits
    quantize = lambda a: Q(round(a*scale), scale)
    x = [quantize(v) for v in seed]
    reason = 'no strict invariant contracting box at this precision'
    for iteration in range(steps + 1):
        jac = [[evaluate(f, x, j) for j in range(n)] for f in system]
        mat = inverse(jac)
        if mat is None:
            return {'status': 'inconclusive', 'reason': 'singular center Jacobian'}
        residual = [evaluate(f, x) for f in system]
        correction = [sum(c*v for c, v in zip(row, residual)) for row in mat]
        # With a true Newton displacement near zero, the grid spacing still gives
        # a positive box. A boundary root or q == 1 never passes.
        size = max(Q(1, scale), 2 * max(map(abs, correction)))
        if all(abs(v - target) + size <= neighborhood for v, target in zip(x, seed)):
            witness = {'center': list(map(str, x)), 'radius': [str(size)]*n,
                       'preconditioner': [list(map(str, row)) for row in mat]}
            if form == 'combined':
                witness['form'] = form
            bounds, _ = derive(system, witness)
            if number(bounds['q']) < 1 and all(number(z) > 0 for z in bounds['margin']):
                return {'status': 'certified', 'witness': witness, 'bounds': bounds}
        else:
            reason = 'proposed box leaves the candidate neighborhood'
        updated = [quantize(v-d) for v, d in zip(x, correction)]
        if x == updated or iteration == steps:
            break
        if any(abs(v-target) > neighborhood for v, target in zip(updated, seed)):
            return {'status': 'inconclusive', 'reason': 'Newton step leaves the candidate neighborhood'}
        x = updated
    return {'status': 'inconclusive', 'reason': reason}


def propose(data, bits=64, steps=8, form='combined'):
    if not 2 <= bits <= 256 or not 0 <= steps <= 32:
        raise ValueError('precision must be 2..256 bits, steps must be 0..32')
    if form not in ('direct','combined'):
        raise ValueError('unknown interval form')
    system, seeds = decode(data)
    records = [{'label': label, **candidate(system, seed, distance, bits, steps, form)}
               for label, (seed, distance) in seeds.items()]
    return {'schema': 'rootbox.proof.v1', 'system_sha256': fingerprint(data), 'records': records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('system')
    parser.add_argument('proof')
    parser.add_argument('--bits', type=int, default=64, help='fractional bits on the Newton grid')
    parser.add_argument('--steps', type=int, default=8)
    parser.add_argument('--form', choices=('direct','combined'), default='combined',
                        help='enclose before or after exact equation combination')
    args = parser.parse_args()
    try:
        source, dest = Path(args.system), Path(args.proof)
        if source.resolve() == dest.resolve() or (dest.exists() and source.samefile(dest)):
            raise ValueError('choose a proof path different from the input')
        data = read_json(source)
        proof = propose(data, args.bits, args.steps, args.form)
        summary = replay(data, proof)
        payload = json.dumps(proof, indent=2) + '\n'
        if len(payload.encode()) > 16 * 1024 * 1024:
            raise ValueError('proof exceeds the 16 MiB replay limit; split the candidates')
        with NamedTemporaryFile(mode='w', dir=dest.parent, delete=False) as out:
            temp = out.name
            try:
                out.write(payload)
                out.flush()
                os.fsync(out.fileno())
            except BaseException:
                os.unlink(temp)
                raise
        try:
            os.replace(temp, dest)
        finally:
            Path(temp).unlink(missing_ok=True)
        print(json.dumps(summary, indent=2))
    except (ValueError, ZeroDivisionError, OSError, RecursionError) as exc:
        parser.exit(2, f'proposal failed: {exc}\n')


if __name__ == '__main__':
    main()
