"""Measure exact enumeration, certificate size and limit behavior on fixed inputs."""
import platform
from time import perf_counter

from quorum import DEFAULT_WORK, LimitError, analyze, canonical


def majority(size):
    nodes = [f'r{i:02}' for i in range(size)]
    return {role: {'k': size // 2 + 1, 'of': nodes} for role in ('read', 'write')}


def run():
    print(f'Python {platform.python_version()} | {platform.machine()} | one process')
    repeated = {'read': {'k': 12, 'of': ['a']*24}, 'write': 'a'}
    mixed = {'read': {'k': 12, 'of': [{'k': 1, 'of': ['a','b']}, {'k': 1, 'of': ['b','c']}] * 12},
             'write': 'c'}
    for label, policy, budget in [
        ('12/24 repeated a', repeated, 5000), ('12/24 overlapping groups', mixed, 5000),
        ('7/13', majority(13), 30000), ('8/15', majority(15), DEFAULT_WORK),
        ('9/17', majority(17), DEFAULT_WORK), ('10/19', majority(19), DEFAULT_WORK),
    ]:
        start = perf_counter()
        try:
            cert = analyze(policy, budget)
            elapsed = perf_counter() - start
            rows = cert['roles']['read']
            print(f'{label:26} work={budget:7} read_quorums={len(rows["minimal_quorums"]):5} '
                  f'read_cuts={len(rows["minimal_failure_cuts"]):5} '
                  f'JSON_bytes={len(canonical(cert)) + 1:8} analysis_seconds={elapsed:.4f}')
        except LimitError as e:
            print(f'{label:26} work={budget:7} limit={e} seconds={perf_counter()-start:.4f}')


if __name__ == '__main__':
    run()
