"""Audit historical support for a regime and compare a held-out case to a reference cycle."""
from collections import Counter
import math

from isolator import compare, digest, score


def condition_audit(m, q, rows, group, selected):
    # Reconstruct the *same* reference and calibration matrices used by the frozen model.
    tr = [r for r in rows if r[0] <= m['train_end'] and r[1] == '0']
    cal = [r for r in rows if m['train_end'] < r[0] <= m['cal_end'] and r[1] == '0']
    for segment, key in ((tr, 'train_digest'), (cal, 'calibration_digest')):
        if digest([(r[0], r[2]) for r in segment]) != m[key]:
            raise ValueError('source does not reproduce frozen training/calibration rows')
    rows_by_id = {r[0]:r for r in rows}
    if any(group not in r[3] or not r[3][group] for r in tr + cal):
        raise ValueError('missing operating condition on reference rows')
    training = Counter(r[3][group] for r in tr)
    calibration = Counter(r[3][group] for r in cal)
    buckets = {}
    for c in q['cases']:
        r = rows_by_id.get(c['cycle'])
        if (r is None or r[2] != c['values'] or r[1] != c['label'] or
                not c['context'].get(group) or r[3].get(group) != c['context'][group]):
            raise ValueError('future queue reading, label or condition differs from source')
        value = r[3][group]
        bucket = buckets.setdefault(value, {'normal':0,'leak':0,'unlabeled':0,
                                            'iso_alerts':0,'mad_alerts':0,'iso_false_alarms':0,'mad_false_alarms':0})
        key = {'':'unlabeled', '0':'normal','1':'leak'}[c['label']]
        bucket[key] += 1
        for name in ('iso','mad'):
            if c[name+'_alert']:
                bucket[name+'_alerts'] += 1
                if c['label'] == '0':
                    bucket[name+'_false_alarms'] += 1
    by_condition = {}
    for value in sorted(training.keys() | calibration.keys() | buckets.keys()):
        by_condition[value] = {'training_normal':training[value], 'calibration_normal':calibration[value],
                               'calibrated_condition':bool(calibration[value]), 'holdout':buckets.get(value)}
    chosen = next((c for c in q['cases'] if c['cycle'] == selected), None)
    if chosen is None:
        raise ValueError('selected cycle absent from future queue')
    current = rows_by_id[selected]
    condition = current[3][group]
    same = [r for r in cal if r[3][group] == condition]
    pool = same or cal
    # Distances are in the same robust marginal scale units as the baseline; constant features omitted.
    scales = [s for _,s in m['mad']]
    if not any(scales):
        raise ValueError('reference distance undefined: all sensor scales are zero')
    def distance(ref):
        terms = [(x-y)/s for x,y,s in zip(current[2],ref[2],scales) if s]
        return math.hypot(*terms) / math.sqrt(len(terms))
    near = min(pool, key=lambda r:(distance(r),r[0]))
    comparison = compare(m, current, near, range(len(m['trees'])))
    tree_results = comparison['trees']
    strongest = min(tree_results, key=lambda t:(-abs(t['delta']),t['tree']))
    anchor = {'cycle':near[0], 'condition':near[3][group], 'calibration_reference_count':len(pool),
              'same_condition':bool(same), 'rms_standardized_distance':distance(near),
              'case_score':chosen['iso_score'], 'anchor_score':score(m,near[2])[0],
              'shorter':sum(t['delta'] < 0 for t in tree_results),
              'longer':sum(t['delta'] > 0 for t in tree_results),
              'equal':sum(t['delta'] == 0 for t in tree_results),
              'features':m['features'], 'largest_absolute_path_difference':strongest}
    future_ids = {cycle for cycle in rows_by_id if cycle > m['cal_end']}
    queue_ids = {case['cycle'] for case in q['cases']}
    coverage = {'source_future_cycles': len(future_ids), 'queue_cycles': len(queue_ids),
                'complete': future_ids == queue_ids}
    return {'coverage': coverage, 'model':q['model'], 'group':group,'conditions':by_condition, 'case_cycle':selected,
            'case_condition':condition, 'anchor':anchor,
            'source_context_digest':digest([[i,raw[group]] for i,_,_,raw in rows if group in raw])}
