"""Static top-K lists at cutoff. Every held loan counts, including impossible hits."""
from collections import Counter, defaultdict
from formats import iso_day
from strata import Stratification


def evaluate(shelf, events, k, with_strata=False):
    cutoff = iso_day(shelf.data['cutoff'])
    held = defaultdict(list)
    for event in events:
        if event.day >= cutoff:
            held[event.reader].append(event.item)
    if not held:
        raise ValueError('empty holdout at this cutoff')
    groups = {g: Counter() for g in ('all','warm','cold')}
    metrics = {m: {g: [0,0.0] for g in groups} for m in ('neighbor','popularity')}
    covered = {m: set() for m in metrics}
    strata = Stratification() if with_strata else None
    for reader, targets in held.items():
        history = shelf.histories.get(reader, set())
        group = 'warm' if history else 'cold'
        for cohort in ('all', group):
            counts = groups[cohort]
            counts['readers'] += 1
            counts['events'] += len(targets)
            counts['repeat_training_item'] += sum(i in history for i in targets)
            counts['unseen_catalog'] += sum(i not in shelf.pop for i in targets)
            counts['eligible'] += sum(i in shelf.pop and i not in history for i in targets)
        ranks = {}
        for method in metrics:
            items = shelf.rank(reader, k, popularity=method=='popularity', explain=False)
            covered[method].update(items)
            rank = {item: n for n,item in enumerate(items, 1)}
            ranks[method] = rank
            hits = sum(i in rank for i in targets)
            reciprocal = sum(1/rank[i] for i in targets if i in rank)
            for cohort in ('all', group):
                accumulator = metrics[method][cohort]
                accumulator[0] += hits
                accumulator[1] += reciprocal
        if strata is not None:
            strata.record(shelf, history, targets, ranks)
    scores = {}
    for method in metrics:
        scores[method] = {'catalog_coverage': len(covered[method])/len(shelf.pop),
                          'distinct_recommended': len(covered[method])}
        for cohort,(hits,rr) in metrics[method].items():
            n = groups[cohort]['events']
            scores[method][cohort] = dict(hits=hits, hit_at_k=hits/n if n else None,
                                         mrr_at_k=rr/n if n else None)
    report = dict(cutoff=str(cutoff), k=k, train_events=shelf.data['training_events'],
                train_readers=len(shelf.histories), train_items=len(shelf.pop),
                train_pairs=len(shelf.data['pairs']), groups=groups, methods=scores)
    if strata is not None:
        report['strata'] = strata.report()
    return report
