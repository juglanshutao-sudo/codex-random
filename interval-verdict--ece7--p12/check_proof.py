"""Verify a saved Allen refutation against the input, independently of the solver."""
import argparse
import sys
from functools import lru_cache
from itertools import combinations, product

from jsonio import emit, load
from schema import validate


# A word orders the endpoints of the first (a,b) and second (c,d) interval.
# Letters in the same group coincide. This specification also defines leaf checks.
WORDS = {
    'before': 'a b c d', 'meets': 'a bc d', 'overlaps': 'a c b d',
    'starts': 'ac b d', 'during': 'c a b d', 'finishes': 'c a bd',
    'equals': 'ac bd', 'finished_by': 'a c bd', 'contains': 'a c d b',
    'started_by': 'ac d b', 'overlapped_by': 'c a d b', 'met_by': 'c ad b',
    'after': 'c d a b',
}
ATOMS = frozenset(WORDS)


class InvalidProof(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidProof(message)


@lru_cache(maxsize=1)
def reference_algebra():
    """Generate compositions from all weak orders of three proper intervals."""
    points = list(combinations(range(6), 2))
    words = {word: atom for atom, word in WORDS.items()}
    atoms = {}
    for left, right in product(points, repeat=2):
        values = left + right
        word = ' '.join(''.join(c for c, v in zip('abcd', values) if v == r)
                        for r in sorted(set(values)))
        atoms[left, right] = words[word]
    converse = {atom: atoms[b, a] for (a, b), atom in atoms.items()}
    table = {(p, q): set() for p, q in product(ATOMS, repeat=2)}
    for a, b, c in product(points, repeat=3):
        table[atoms[a, b], atoms[b, c]].add(atoms[a, c])
    return converse, table


def labels(raw, allowed, where):
    require(isinstance(raw, list) and all(isinstance(x, str) and x in allowed for x in raw),
            f'{where}: invalid label list')
    require(len(raw) == len(set(raw)), f'{where}: repeated label')
    return frozenset(raw)


def replay(names, rows, trace):
    """Return independently justified domains and the first empty-domain index."""
    require(isinstance(trace, list), 'missing trace list')
    converse, table = reference_algebra()
    position = {name: i for i, name in enumerate(names)}
    inputs = {tag: (a, b, allowed) for tag, a, b, allowed in rows}
    domains = {(i, j): ATOMS if i != j else frozenset(['equals'])
               for i, j in product(range(len(names)), repeat=2)}
    provenance = dict.fromkeys(domains, frozenset())
    empty = None

    def interval(item, key):
        value = item.get(key)
        require(isinstance(value, str) and value in position, f'unknown interval at {key}')
        return position[value]

    for k, step in enumerate(trace):
        require(isinstance(step, dict), f'step {k}: expected object')
        a, b = interval(step, 'left'), interval(step, 'right')
        prior = domains[a, b]
        require(prior == labels(step.get('before'), ATOMS, 'before'), f'step {k}: wrong prior')
        sources = provenance[a, b]
        common = {'left','right','before','candidate','after','sources'}
        if 'input' in step:
            require(set(step) == common | {'input'}, f'step {k}: invalid input fields')
            tag = step['input']
            require(isinstance(tag, str) and tag in inputs, f'step {k}: unknown constraint')
            x, y, candidate = inputs[tag]
            require((x, y) == (a, b), f'step {k}: wrong constraint endpoints')
            sources = sources | {tag}
        else:
            require(set(step) == common | {'via','left_premise','right_premise'},
                    f'step {k}: invalid composition fields')
            h = interval(step, 'via')
            require(len({a,b,h}) == 3, f'step {k}: invalid path')
            left, right = domains[a, h], domains[h, b]
            require(left == labels(step['left_premise'], ATOMS, 'left premise') and
                    right == labels(step['right_premise'], ATOMS, 'right premise'),
                    f'step {k}: invalid path premises')
            candidate = frozenset().union(*(table[x,y] for x,y in product(left,right)))
            sources = sources | provenance[a,h] | provenance[h,b]
        after = prior & candidate
        require(candidate == labels(step['candidate'], ATOMS, 'candidate') and
                after == labels(step['after'], ATOMS, 'after') and after != prior,
                f'step {k}: invalid inference')
        require(sources == labels(step['sources'], inputs, 'sources'), f'step {k}: wrong sources')
        domains[a,b] = after
        domains[b,a] = frozenset(converse[x] for x in after)
        provenance[a,b] = provenance[b,a] = sources
        if not after:
            require(k == len(trace)-1, 'trace continues after contradiction')
            empty = k
    return domains, empty


def check_path_closure(names, rows, domains, pairs):
    order = list(combinations(range(len(names)), 2))
    require(isinstance(pairs, list) and len(pairs) == len(order), 'incomplete pair report')
    for entry, (a,b) in zip(pairs, order):
        require(isinstance(entry, dict) and set(entry) == {'left','right','allow'} and
                (entry['left'], entry['right']) == (names[a], names[b]), 'invalid pair report')
        require(domains[a,b] == labels(entry['allow'], ATOMS, 'allow'), 'wrong pair domain')
    for tag, a, b, allowed in rows:
        require(domains[a,b] <= allowed, f'input {tag} not enforced')
    _, table = reference_algebra()
    for a, b in order:
        for h in range(len(names)):
            if h in (a,b):
                continue
            left, right = domains[a,h], domains[h,b]
            if ATOMS in (left,right):
                continue
            composite = set().union(*(table[p,q] for p,q in product(left,right)))
            require(domains[a,b] <= composite, 'claimed closure has an unprocessed reduction')


def strict_cycle(size, choices):
    """A positive-weight cycle makes the lower bounds on endpoints infeasible."""
    edges = [(2*i, 2*i+1, 1) for i in range(size)]
    for a, b, atom in choices:
        point = dict(zip('abcd', (2*a, 2*a+1, 2*b, 2*b+1)))
        previous = None
        for group in WORDS[atom].split():
            head = point[group[0]]
            for letter in group[1:]:
                other = point[letter]
                edges.extend([(head,other,0), (other,head,0)])
            if previous is not None:
                edges.append((previous,head,1))
            previous = head
    # Bellman-Ford on lower bounds: a change on pass |V| implies a positive cycle.
    ranks = [0] * (2 * size)
    for _ in range(len(ranks)):
        changed = False
        for a, b, distance in edges:
            if ranks[b] < ranks[a] + distance:
                ranks[b] = ranks[a] + distance
                changed = True
        if not changed:
            return False
    return bool(ranks)


def pair(raw, n):
    require(isinstance(raw, list) and len(raw) == 2 and all(type(x) is int for x in raw)
            and 0 <= raw[0] < raw[1] < n, 'invalid interval indices')
    return tuple(raw)


def atom(raw, n):
    require(isinstance(raw, list) and len(raw) == 3 and
            isinstance(raw[2], str) and raw[2] in ATOMS, 'invalid atomic assumption')
    return (*pair(raw[:2], n), raw[2])


def check_tree(names, rows, domains, report):
    proof = report['proof']
    require(isinstance(proof, dict) and set(proof) == {'interval_order','fixed','tree'}
            and proof['interval_order'] == names, 'invalid proof header or interval order')
    n = len(names)
    original = {tuple(sorted((a,b))) for _,a,b,_ in rows if a != b}
    fixed = {(a,b,next(iter(domains[a,b]))) for a,b in original if len(domains[a,b]) == 1}
    require(isinstance(proof['fixed'], list), 'invalid fixed list')
    supplied = [atom(item, n) for item in proof['fixed']]
    require(len(supplied) == len(fixed) and set(supplied) == fixed, 'wrong fixed assumptions')
    tree = proof['tree']
    require(isinstance(tree, list) and tree and type(report['visited']) is int and
            report['visited'] == len(tree), 'invalid tree size')
    children = [[] for _ in tree]
    splits = {}
    for i, node in enumerate(tree):
        require(isinstance(node, dict) and set(node) in
                ({'parent','choice','split'}, {'parent','choice','outcome'}), f'node {i}: invalid shape')
        parent = node['parent']
        if i == 0:
            require(parent is None and node['choice'] is None, 'invalid root')
        else:
            require(type(parent) is int and 0 <= parent < i and parent in splits,
                    f'node {i}: invalid parent')
            a,b,r = atom(node['choice'], n)
            require((a,b) == splits[parent] and r in domains[a,b], f'node {i}: invalid child choice')
            children[parent].append(r)
        if 'split' in node:
            a,b = pair(node['split'], n)
            require((a,b) in original and 1 < len(domains[a,b]) < len(ATOMS),
                    f'node {i}: split outside constrained domain')
            splits[i] = (a,b)
        else:
            require(node['outcome'] == 'strict_cycle', f'node {i}: incomplete leaf')
    for i, (a,b) in splits.items():
        require(len(children[i]) == len(domains[a,b]) and set(children[i]) == domains[a,b],
                f'node {i}: branches do not cover each atom exactly once')
    leaves = 0
    for i in range(len(tree)):
        if i in splits:
            continue
        choices = list(fixed)
        seen = set()
        cursor = i
        while cursor:
            a,b,r = tree[cursor]['choice']
            require((a,b) not in seen, f'leaf {i}: repeated ancestral split')
            seen.add((a,b))
            choices.append((a,b,r))
            cursor = tree[cursor]['parent']
        require(strict_cycle(n, choices), f'leaf {i}: endpoint constraints admit a model')
        leaves += 1
    return leaves


def verify(names, rows, report):
    require(isinstance(report, dict) and report.get('global') == 'unsatisfiable',
            'report does not claim a proved unsatisfiable conclusion')
    common = {'global','local','trace','reason'}
    reason = report.get('reason')
    if reason == 'empty_relation':
        require(set(report) == common and report['local'] == 'inconsistent', 'invalid local report')
    elif reason == 'exhausted':
        require(set(report) == common | {'visited','pairs','proof'} and
                report['local'] == 'path_consistent', 'invalid exhaustive report')
    else:
        raise InvalidProof('unrecognized refutation type')
    domains, empty = replay(names, rows, report['trace'])
    if reason == 'empty_relation':
        require(empty is not None, 'trace has no contradiction')
        leaves = 0
    else:
        require(empty is None, 'exhaustive report has a local contradiction')
        check_path_closure(names, rows, domains, report['pairs'])
        leaves = check_tree(names, rows, domains, report)
    return {'valid': True, 'reason': reason, 'trace_steps': len(report['trace']),
            'contradictory_leaves': leaves}


def main():
    parser = argparse.ArgumentParser(description='独立核验 Allen 局部或穷尽无解证据')
    parser.add_argument('network')
    parser.add_argument('report')
    args = parser.parse_args()
    try:
        if args.network == args.report == '-':
            raise ValueError('network and report cannot both consume stdin')
        names, rows = validate(load(args.network))
        result = verify(names, rows, load(args.report))
    except InvalidProof as error:
        emit({'valid': False, 'error': str(error)})
        return 1
    except (OSError, ValueError, RecursionError) as error:
        print(f'input: {error}', file=sys.stderr)
        return 2
    emit(result)
    return 0


if __name__ == '__main__':
    sys.exit(main())
