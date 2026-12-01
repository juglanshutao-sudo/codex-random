"""Binary co-borrowing with support shrinkage; all scores use integer millionths."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt
import re

from formats import iso_day, read_json

SCALE = 1_000_000
SHRINK = 5
PRIOR_UNITS = 1000


def pair_support(histories):
    pairs = Counter()
    for items in histories.values():
        pairs.update(combinations(sorted(items), 2))
    return pairs


def valid_id(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def train(events, cutoff, excluded, source):
    histories = defaultdict(set)
    count = 0
    for event in events:
        if event.day >= cutoff:
            if event.event_id in excluded:
                raise ValueError('a correction targets the held-out period')
            continue
        if event.event_id not in excluded:
            histories[event.reader].add(event.item)
            count += 1
    if not count:
        raise ValueError('empty training split after corrections')
    pairs = pair_support(histories)
    return dict(format='shelf-model/1', cutoff=str(cutoff), source_sha256=source,
                shrinkage=SHRINK, training_events=count, exclusions=len(excluded),
                histories={u: sorted(items) for u, items in histories.items()},
                pairs=[[a,b,n] for (a,b),n in sorted(pairs.items())])


class Shelf:
    @classmethod
    def open(cls, path):
        try:
            return cls(read_json(path))
        except (TypeError, KeyError, ValueError) as exc:
            raise ValueError(f'invalid model: {exc}') from exc

    def __init__(self, data):
        if not isinstance(data, dict) or data.get('format') != 'shelf-model/1':
            raise ValueError('unsupported or missing model format')
        if type(data.get('shrinkage')) is not int or data['shrinkage'] != SHRINK:
            raise ValueError('unsupported shrinkage')
        if not re.fullmatch('[0-9a-f]{64}', data['source_sha256']):
            raise ValueError('invalid source fingerprint')
        iso_day(data['cutoff'])
        for field in ('training_events', 'exclusions'):
            if type(data[field]) is not int or data[field] < 0:
                raise ValueError(f'invalid {field}')
        histories = data['histories']
        if not isinstance(histories, dict) or not histories:
            raise ValueError('missing reader histories')
        self.data = data
        self.histories = {}
        self.pop = Counter()
        for reader, items in histories.items():
            if not valid_id(reader) or not isinstance(items, list) or not items:
                raise ValueError('invalid reader history')
            if not all(map(valid_id, items)) or len(set(items)) != len(items):
                raise ValueError('invalid or repeated history item')
            self.histories[reader] = set(items)
            self.pop.update(items)
        if sum(self.pop.values()) > data['training_events']:
            raise ValueError('histories exceed reported training events')
        expected = pair_support(self.histories)
        if not isinstance(data['pairs'], list) or len(data['pairs']) != len(expected):
            raise ValueError('pair index incomplete or duplicated')
        self.pop_order = sorted(self.pop, key=lambda i: (-self.pop[i], i))
        self.peak = max(self.pop.values())
        self.edges = defaultdict(dict)
        for pair in data['pairs']:
            if not isinstance(pair, list) or len(pair) != 3:
                raise ValueError('invalid pair record')
            a, b, n = pair
            if not valid_id(a) or not valid_id(b) or type(n) is not int:
                raise ValueError('invalid pair IDs or support type')
            if expected.pop((a, b), None) != n:
                raise ValueError('pair support differs from reader histories')
            units = round(SCALE * n / sqrt(self.pop[a]*self.pop[b]) * n/(n+SHRINK))
            self.edges[a][b] = self.edges[b][a] = (n, units)

    def explain_edge(self, seed, item):
        overlap, units = self.edges[seed][item]
        return dict(kind='shared_readers', seed=seed, overlap=overlap,
                    seed_readers=self.pop[seed], item_readers=self.pop[item], units=units)

    def related(self, seed, k):
        neighbors = self.edges.get(seed, {})
        ordered = sorted(neighbors, key=lambda i: (-neighbors[i][1], -self.pop[i], i))
        return [dict(item=i, score_units=neighbors[i][1],
                     contributions=[self.explain_edge(seed,i)]) for i in ordered[:k]]

    def rank(self, reader, k, *, popularity=False, explain=True):
        history = self.histories.get(reader, set())
        scores = Counter()
        if not popularity:
            for seed in history:
                for item, (_, units) in self.edges.get(seed, {}).items():
                    if item not in history:
                        scores[item] += units
        # Any candidate outside this union has zero neighborhood evidence and a
        # prior no larger than the kth unseen item in popularity order.
        count = 0
        for item in self.pop_order:
            if item not in history:
                scores.setdefault(item, 0)
                count += 1
                if count == k:
                    break
        for item in scores:
            scores[item] += self.prior(item)
        ordered = sorted(scores, key=lambda i: (-scores[i], -self.pop[i], i))[:k]
        if not explain:
            return ordered
        rows = []
        for item in ordered:
            parts = [dict(kind='popularity_prior', item_readers=self.pop[item],
                          peak_readers=self.peak, units=self.prior(item))]
            if not popularity:
                parts.extend(self.explain_edge(seed,item) for seed in sorted(history)
                             if item in self.edges.get(seed, {}))
            rows.append(dict(item=item, score_units=scores[item], contributions=parts))
        return rows

    def prior(self, item):
        return round(PRIOR_UNITS * self.pop[item] / self.peak)
