"""Exact finite coverage using the character distinctions observable by this PEG."""
from itertools import product
from math import prod

from peg import classify, evaluate, walk

KINDS = ('added', 'removed', 'tree')


def validate_domain(alphabet, max_length, budget):
    if (not isinstance(alphabet, str) or not alphabet or len(set(alphabet)) != len(alphabet)
            or len(alphabet) > 64):
        raise ValueError('alphabet requires 1 to 64 distinct Unicode code points')
    alphabet.encode('utf-8')
    if type(max_length) is not int or not 0 <= max_length <= 64:
        raise ValueError('length must be 0..64')
    if type(budget) is not int or not 1 <= budget <= 100_000:
        raise ValueError('budget must be 1..100000')
    return ''.join(sorted(alphabet))


def alphabet_classes(pair, alphabet):
    """Every literal code point receives its own class; dot cannot distinguish the rest."""
    literal_chars = set()
    for grammar in pair:
        for rule in grammar.rules.values():
            for expr in walk(rule):
                if expr.op == 'literal':
                    literal_chars.update(expr.value)
    classes = [char for char in alphabet if char in literal_chars]
    ordinary = ''.join(char for char in alphabet if char not in literal_chars)
    if ordinary:
        classes.append(ordinary)
    return sorted(classes, key=lambda group: group[0])


def make_cover(pair, public, alphabet, max_length, budget, start=None):
    alphabet = validate_domain(alphabet, max_length, budget)
    classes = alphabet_classes(pair, alphabet)
    required = sum(len(classes)**n for n in range(max_length + 1))
    if required > budget:
        raise ValueError(f'complete cover requires {required} representatives, budget is {budget}')
    index = {char: i for i, char in enumerate(alphabet)}
    report = {'format': 'peg-witness-cover/1', 'alphabet': alphabet, 'max_length': max_length,
              'public': sorted(public), 'start_override': start, 'classes': classes,
              'concrete_inputs': 0, 'representatives_checked': 0, 'levels': [],
              'differences': dict.fromkeys(KINDS, 0), 'witnesses': {}}
    for length in range(max_length + 1):
        counts = dict.fromkeys(KINDS, 0)
        level = {'length': length, 'concrete_inputs': 0, 'representatives_checked': 0,
                 'differences': counts}
        for groups in product(classes, repeat=length):
            word = ''.join(group[0] for group in groups)
            multiplicity = prod(len(group) for group in groups)
            old, new = [evaluate(g, word, public, start) for g in pair]
            kind = classify(old, new)
            if kind:
                counts[kind] += multiplicity
                if kind not in report['witnesses']:
                    # The smallest member of each Cartesian cell is its representative.
                    # The generation order sorts those minima even for disjoint alphabets.
                    earlier = 0
                    for char in word:
                        earlier = earlier * len(alphabet) + index[char]
                    shorter = report['concrete_inputs']
                    report['witnesses'][kind] = {
                        'input': word, 'length': length, 'rank': shorter + earlier + 1,
                        'all_shorter_checked': shorter, 'earlier_same_length_checked': earlier,
                        'old': old, 'new': new}
            level['concrete_inputs'] += multiplicity
            level['representatives_checked'] += 1
        for kind in KINDS:
            report['differences'][kind] += counts[kind]
        report['levels'].append(level)
        report['concrete_inputs'] += level['concrete_inputs']
        report['representatives_checked'] += level['representatives_checked']
    return report
