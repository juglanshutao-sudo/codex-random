"""Time V1 signature refinement and the current partitioner on the same reachable input."""
import argparse
from collections import defaultdict
import csv
import platform
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from finiteglass import DFA, partition, reachable


def signatures(machine, states):
    """The full-table V1 reference (also used to compare exact partitions)."""
    groups = {q: int(q in machine.accept) for q in states}
    while True:
        labels = {}
        refined = {}
        for state in states:
            signature = (groups[state], tuple(groups[machine.step(state, a)] for a in machine.alphabet))
            refined[state] = labels.setdefault(signature, len(labels))
        if len(set(groups.values())) == len(labels):
            return refined
        groups = refined


def chain(size):
    states = list(map(str, range(size)))
    return DFA({'states': states, 'start': '0', 'accept': [states[-1]], 'alphabet': ['next'],
                'transitions': {a: {'next': b} for a, b in zip(states, states[1:])}})


def blocks(groups):
    members = defaultdict(set)
    for q, group in groups.items():
        members[group].add(q)
    return {frozenset(v) for v in members.values()}


def measure(method, machine, states, repeat):
    times = []
    for _ in range(repeat):
        start = perf_counter()
        groups = method(machine, states)
        times.append(perf_counter()-start)
    return median(times), groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sizes', nargs='+', type=int, default=[128, 512, 1024])
    parser.add_argument('--repeat', type=int, default=3)
    args = parser.parse_args()
    if min(args.sizes + [args.repeat]) < 1:
        parser.error('sizes and repeat must be positive')
    print(f'# {platform.python_implementation()} {platform.python_version()} / {platform.system()} '
          f'{platform.machine()} / {args.repeat} runs per method, median elapsed time')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['declared_chain_states', 'reachable_with_sink', 'quotient_states',
                     'v1_signature_ms', 'v3_splitter_ms'])
    for size in args.sizes:
        machine = chain(size)
        states = reachable(machine)
        first, old = measure(signatures, machine, states, args.repeat)
        second, new = measure(partition, machine, states, args.repeat)
        assert blocks(old) == blocks(new) and len(set(new.values())) == size+1
        writer.writerow([size, len(states), len(set(new.values())), f'{first*1000:.3f}', f'{second*1000:.3f}'])


if __name__ == '__main__':
    main()
