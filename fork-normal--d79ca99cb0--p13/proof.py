"""Replay evidence against the supplied TRS. Does not import the search engine."""
import hashlib
import json
from terms import apply, overlaps, successors

FORMAT = 'fork-normal/2'
LEGACY_FORMAT = 'fork-normal/1'


def rules_digest(rules):
    body = [[r.name, str(r.lhs), str(r.rhs)] for r in rules]
    return hashlib.sha256(json.dumps(body, separators=(',', ':')).encode()).hexdigest()


def verdict(entries):
    statuses = {e['result']['status'] for e in entries}
    if statuses.intersection({'distinct-normal-forms', 'disjoint-closed-sets'}):
        return 'nonconfluent'
    if 'unknown' in statuses:
        return 'unknown'
    return 'locally-confluent'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_closed_set(nodes, root, table, bounds):
    require(type(nodes) is list and 1 <= len(nodes) <= bounds['states'], 'invalid closed set size')
    require(nodes[0] == {'term': str(root)}, 'closed set has wrong root')
    terms = [root]
    depths = [0]
    members = {root}
    for node in nodes[1:]:
        require(type(node) is dict and set(node) == {'term', 'parent', 'rule', 'position'},
                'invalid closed set node')
        parent = node['parent']
        require(type(parent) is int and 0 <= parent < len(terms), 'invalid closed set parent')
        depth = depths[parent] + 1
        require(depth <= bounds['depth'], 'closed set path exceeds depth')
        require(type(node['position']) is list, 'expected position array')
        t = apply(table[node['rule']], terms[parent], node['position'])
        require(str(t) == node['term'], 'closed set step differs')
        require(t not in members, 'duplicate closed set term')
        members.add(t)
        terms.append(t)
        depths.append(depth)
    for t in terms:
        for child, rule, pos in successors(table.values(), t):
            require(child in members, f'closed set misses successor via {rule}@{pos}')
    return members


def replay(rules, cert):
    require(type(cert) is dict and cert.get('format') in (FORMAT, LEGACY_FORMAT), 'unknown proof format')
    require(cert.get('rules_sha256') == rules_digest(rules), 'rule fingerprint differs')
    bounds = cert['bounds']
    require(type(bounds) is dict and type(bounds.get('depth')) is int and
            bounds['depth'] >= 0 and type(bounds.get('states')) is int and
            bounds['states'] >= 1, 'invalid search bounds')
    entries = cert['forks']
    expected = list(overlaps(rules))
    require(isinstance(entries, list) and len(entries) == len(expected), 'incomplete peak coverage')
    table = {r.name: r for r in rules}
    for index, ((desc, peak, left, right), entry) in enumerate(zip(expected, entries), 1):
        # Exact serialized comparison distinguishes bool, float and int in positions.
        require(json.dumps(desc, sort_keys=True) == json.dumps(entry['overlap'], sort_keys=True),
                f'fork {index}: overlap differs')
        require(apply(table[desc['outer']], peak, ()) == left and
                apply(table[desc['inner']], peak, desc['position']) == right,
                f'fork {index}: initial rewrite differs')
        res = entry['result']
        status = res['status']
        if status == 'disjoint-closed-sets':
            require(cert['format'] == FORMAT, 'closed sets require format v2')
            require(set(res) == {'status', 'sets'} and type(res['sets']) is list and
                    len(res['sets']) == 2, 'expected two closed sets')
            a, b = [check_closed_set(nodes, root, table, bounds)
                    for nodes, root in zip(res['sets'], (left, right))]
            require(a.isdisjoint(b), f'fork {index}: closed sets intersect')
            continue
        if status == 'unknown':
            # Unknown only attests to the peak, never to absence of a join.
            require(set(res) == {'status', 'observations'}, 'unexpected unknown claim')
            obs = res['observations']
            require(isinstance(obs, list) and len(obs) == 2, 'invalid observations')
            for item in obs:
                require(type(item) is dict and type(item['visited']) is int and
                        1 <= item['visited'] <= bounds['states'] and type(item['limits']) is list and
                        all(reason in ('depth', 'states', 'term-size') for reason in item['limits']),
                        'invalid frontier observation')
            continue
        require(status in ('joined', 'distinct-normal-forms'), 'invalid proof status')
        paths = res['paths']
        require(type(paths) is list and len(paths) == 2, 'expected two paths')
        ends = []
        for root, path in zip((left, right), paths):
            require(type(path) is list and len(path) <= bounds['depth'] and
                    len(path) < bounds['states'], 'invalid witness path length')
            t = root
            for step in path:
                require(type(step['position']) is list, 'expected position array')
                t = apply(table[step['rule']], t, step['position'])
                require(str(t) == step['result'], f'fork {index}: rewrite result differs')
            ends.append(t)
        if status == 'joined':
            require(ends[0] == ends[1], f'fork {index}: endpoints differ')
        else:
            require(ends[0] != ends[1], f'fork {index}: identical normal forms')
            require(all(next(successors(rules, t), None) is None for t in ends),
                    f'fork {index}: endpoint is reducible')
    require(cert['verdict'] == verdict(entries), 'incorrect overall verdict')
    return cert['verdict']
