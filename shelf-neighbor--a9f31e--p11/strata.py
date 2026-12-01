"""Post-hoc partitions of the original event denominator. Only aggregate counts leave here."""
from collections import Counter


def support_band(n):
    if n == 0:
        return 'absent'
    if n == 1:
        return '1'
    if n < 5:
        return '2-4'
    if n < 20:
        return '5-19'
    return '20+'


def reach_class(item, support, history, connected):
    if not support:
        return 'outside_training_catalog'
    if item in history:
        return 'already_borrowed'
    if not history:
        return 'cold_catalog_candidate'
    if item in connected:
        return 'warm_with_edge'
    return 'warm_without_edge'


class Stratification:
    def __init__(self):
        categories = {
            'reach': ['outside_training_catalog', 'already_borrowed', 'cold_catalog_candidate',
                      'warm_without_edge', 'warm_with_edge'],
            'target_training_readers': ['absent', '1', '2-4', '5-19', '20+'],
        }
        self.buckets = {name: {group: Counter() for group in groups}
                        for name, groups in categories.items()}

    def record(self, shelf, history, targets, ranks):
        connected = set()
        for seed in history:
            connected.update(shelf.edges.get(seed, {}))
        for item in targets:
            support = shelf.pop[item]
            groups = (('reach', reach_class(item, support, history, connected)),
                      ('target_training_readers', support_band(support)))
            neighbor = ranks['neighbor'].get(item)
            popularity = ranks['popularity'].get(item)
            for name, group in groups:
                counts = self.buckets[name][group]
                counts['events'] += 1
                for method, rank in [('neighbor', neighbor), ('popularity', popularity)]:
                    if rank:
                        counts[method+'_hits'] += 1
                        counts[method+'_rr'] += 1 / rank
                counts['both_hit'] += bool(neighbor and popularity)

    def report(self):
        result = {}
        for name, groups in self.buckets.items():
            result[name] = {}
            for group, c in groups.items():
                n = c['events']
                row = {'events': n, 'both_hit': c['both_hit']}
                for method in ('neighbor','popularity'):
                    hits = c[method+'_hits']
                    row[method] = dict(hits=hits, hit_at_k=hits/n if n else None,
                                       mrr_at_k=c[method+'_rr']/n if n else None)
                result[name][group] = row
        return result
