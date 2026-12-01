"""Document-level audit of a frozen model and editor policy on labeled lines."""
from collections import Counter, defaultdict

from alignment import distance
from channel import decode_line, labels
from review_policy import required_review


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def line_counts(model, row):
    ds = decode_line(model, row)
    truth = row['truth']
    text = ''.join(d['choice'] for d in ds)
    reason = required_review(ds, model['threshold'])
    gold, unmatched = labels(ds, truth)
    errors = distance(text,truth)
    counts = Counter(lines=1, gold_characters=len(truth), edits=errors,
                     unmatched_gold=unmatched,columns=len(ds))
    route = 'deferred' if reason else 'automatic'
    counts[route+'_lines'] += 1
    counts[route+'_gold_characters'] += len(truth)
    counts[route+'_edits'] += errors
    counts[route+'_wrong_lines'] += int(text != truth)
    if reason:
        counts[reason] += 1
    for d, g in zip(ds, gold):
        group = 'accepted' if d['weight'] >= model['threshold'] else 'deferred'
        counts[group+'_columns'] += 1
        counts[group+'_column_errors'] += d['choice'] != g
        counts['proposed_gaps'] += not d['choice']
    return counts


def summarize(c):
    def subset(prefix):
        return dict(lines=c[prefix+'_lines'], wrong_lines=c[prefix+'_wrong_lines'],
                    gold_characters=c[prefix+'_gold_characters'], edits=c[prefix+'_edits'],
                    cer=ratio(c[prefix+'_edits'],c[prefix+'_gold_characters']))
    def columns(prefix):
        count = c[prefix+'_columns']
        errors = c[prefix+'_column_errors']
        return dict(columns=count,errors=errors,error_rate=ratio(errors,count))
    return dict(lines=c['lines'], edits=c['edits'], gold_characters=c['gold_characters'],
                automatic=subset('automatic'), deferred=subset('deferred'),
                automatic_line_coverage=ratio(c['automatic_lines'],c['lines']),
                review_reasons={k:c[k] for k in ('no-observations','empty-consensus','low-support')},
                total_columns=c['columns'], proposed_gaps=c['proposed_gaps'],
                accepted_columns=columns('accepted'),deferred_columns=columns('deferred'),
                accepted_column_coverage=ratio(c['accepted_columns'],c['columns']),
                unmatched_gold_characters=c['unmatched_gold'])


def audit(model, rows):
    docs = defaultdict(lambda: defaultdict(Counter))
    fitted = set(model['documents']['train'] + model['documents']['calibration'])
    for row in rows:
        part, document = row['split'], row['document']
        if part == 'train':
            continue
        if part == 'test' and document in fitted:
            raise ValueError('test document overlaps fitting data')
        if part == 'calibration' and document not in model['documents']['calibration']:
            raise ValueError('unexpected calibration document for this model')
        docs[part][document].update(line_counts(model, row))
    if not docs:
        raise ValueError('supply calibration or test rows to audit')
    report = dict(sources=model['sources'],threshold=model['threshold'],partitions={})
    for name, by_doc in docs.items():
        pooled = Counter()
        for counts in by_doc.values():
            pooled.update(counts)
        report['partitions'][name] = dict(pooled=summarize(pooled),
                                         documents={d:summarize(c) for d,c in by_doc.items()})
    return report
