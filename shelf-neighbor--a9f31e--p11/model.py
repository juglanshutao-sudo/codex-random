"""Binary co-borrowing with support shrinkage; all scores use integer millionths."""
from collections import Counter, defaultdict
from itertools import combinations
from math import sqrt

SCALE = 1_000_000
SHRINK = 5
PRIOR_UNITS = 1000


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
    pairs = Counter()
    for items in histories.values():
        pairs.update(combinations(sorted(items), 2))
    return dict(format='shelf-model/1', cutoff=str(cutoff), source_sha256=source,
                shrinkage=SHRINK, training_events=count, exclusions=len(excluded),
                histories={u: sorted(items) for u, items in histories.items()},
                pairs=[[a,b,n] for (a,b),n in sorted(pairs.items())])


class Shelf:
    def __init__(self, data):
        if data.get('format') != 'shelf-model/1' or data.get('shrinkage') != SHRINK:
            raise ValueError('unsupported model format or shrinkage')
        self.data = data
        self.histories = {u: set(items) for u,items in data['histories'].items()}
        self.pop = Counter()
        for h in self.histories.values():
            self.pop.update(h)
        self.pop_order = sorted(self.pop, key=lambda i: (-self.pop[i], i))
        self.peak = max(self.pop.values())
        self.edges = defaultdict(dict)
        for a,b,n in data['pairs']:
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
