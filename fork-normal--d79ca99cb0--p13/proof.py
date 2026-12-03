"""Replay evidence against the supplied TRS. Does not import the search engine."""
import hashlib
import json
from terms import apply, overlaps, successors

FORMAT = 'fork-normal/1'


def rules_digest(rules):
    body = [[r.name, str(r.lhs), str(r.rhs)] for r in rules]
    return hashlib.sha256(json.dumps(body, separators=(',', ':')).encode()).hexdigest()


def verdict(entries):
    statuses = {e['result']['status'] for e in entries}
    if 'distinct-normal-forms' in statuses:
        return 'nonconfluent'
    if 'unknown' in statuses:
        return 'unknown'
    return 'locally-confluent'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replay(rules, cert):
    require(type(cert) is dict and cert.get('format') == FORMAT, 'unknown proof format')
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
