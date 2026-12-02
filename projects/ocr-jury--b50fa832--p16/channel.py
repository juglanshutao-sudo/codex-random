"""Fit source-specific character confusion rows and decode aligned OCR hypotheses."""
from collections import Counter, defaultdict
from math import exp, log

from alignment import columns, distance, project

THRESHOLDS = (0, .55, .65, .75, .85, .92, .97, .99, 1.01)


def decode_line(model, row):
    names = model['sources']
    offsets = [0] * len(names)
    decisions = []
    for values in columns([row[s] for s in names]):
        candidates = list(dict.fromkeys(values))
        # There is a separate category for a novel symbol in the smoothing distribution.
        alphabet_size = len(set(model['alphabet']).union(values)) + 1
        scores = {}
        for candidate in candidates:
            score = log(model['prior'].get(candidate, 0) + 1)
            for name, observed in zip(names, values):
                counts = model['counts'][name].get(candidate, {})
                fidelity = model['fidelity'][name]
                base = fidelity if observed == candidate else (1 - fidelity) / (alphabet_size - 1)
                probability = (counts.get(observed, 0) + 4 * base) / (sum(counts.values()) + 4)
                score += log(probability)
            scores[candidate] = score
        best = max(scores, key=scores.get)
        # Temper the product of correlated channels. These are relative candidate weights.
        weights = {c: exp((v - scores[best]) / len(names)) for c, v in scores.items()}
        total = sum(weights.values())
        weights = {c: v / total for c, v in weights.items()}
        evidence = {s: [v, offsets[i] if v else None] for i, (s, v) in enumerate(zip(names, values))}
        offsets = [offset + bool(v) for offset, v in zip(offsets, values)]
        decisions.append(dict(choice=best, weight=weights[best], alternatives=weights,
                              evidence=evidence, vote=Counter(values).most_common(1)[0][0]))
    return decisions


def labels(decisions, truth):
    """Match gold to emitted symbols, track missing gold at each intervening boundary."""
    emitted = ''.join(d['choice'] for d in decisions)
    slots, matches = project(emitted, truth)
    missing = [iter(slot) for slot in slots]
    i = 0
    gold = []
    for d in decisions:
        if d['choice']:
            gold.append(matches[i])
            i += 1
        else:
            gold.append(next(missing[i], ''))
    return gold, sum(sum(1 for _ in slot) for slot in missing)


def selective(points, threshold):
    selected = [ok for weight, ok in points if weight >= threshold]
    return dict(columns=len(points), accepted=len(selected), errors=selected.count(False),
                coverage=len(selected) / len(points) if points else None,
                accepted_error=(selected.count(False) / len(selected)) if selected else None)


def fit(rows, sources):
    train = [r for r in rows if r['split'] == 'train']
    cal = [r for r in rows if r['split'] == 'calibration']
    if not train or not cal:
        raise ValueError('both train and calibration documents are required')
    counts = {s: defaultdict(Counter) for s in sources}
    prior = Counter()
    alphabet = {''}
    for r in train:
        # Pairwise true/observed alignment measures substitutions and deletions.
        # A gap trial at every boundary covers both no insertion and an insertion run.
        prior.update(r['truth'])
        for s in sources:
            slots, matches = project(r['truth'], r[s])
            for gold, obs in zip(r['truth'], matches):
                counts[s][gold][obs] += 1
            for insertions in slots:
                counts[s][''].update(insertions or [''])
            alphabet.update(r[s])
        # Estimate how frequent a gap is among aligned competing observations.
        # One opportunity per position of the longest alternative insertion at this boundary.
        slot_sets = [project(r['truth'], r[s])[0] for s in sources]
        prior[''] += sum(max(map(len, runs)) for runs in zip(*slot_sets))
        alphabet.update(r['truth'])
    fidelity = {}
    for s in sources:
        observed = counts[s]
        correct = sum(row[c] for c, row in observed.items() if c)
        total = sum(sum(row.values()) for c, row in observed.items() if c)
        fidelity[s] = (correct + 1) / (total + 2)
    model = dict(format='ocr-jury-channel-1', sources=sources, prior=prior,
                 alphabet=sorted(alphabet), counts=counts, fidelity=fidelity,
                 documents={p:sorted({r['document'] for r in group})
                            for p, group in [('train', train), ('calibration', cal)]})
    single_errors = {s: sum(distance(r['truth'], r[s]) for r in cal) for s in sources}
    model['baseline'] = min(sources, key=single_errors.get)
    points = []
    for row in cal:
        decisions = decode_line(model, row)
        gold, _ = labels(decisions, row['truth'])
        points.extend((d['weight'], d['choice'] == g) for d, g in zip(decisions, gold))
    grid = {t: selective(points, t) for t in THRESHOLDS}
    eligible = [t for t, v in grid.items() if v['accepted'] and v['accepted_error'] <= .01]
    model['threshold'] = max(eligible, key=lambda t: grid[t]['accepted']) if eligible else 1.01
    model['calibration'] = dict(single_edits=single_errors, sweep=grid)
    return model


def score(model, rows):
    held = [r for r in rows if r['split'] == 'test']
    if not held:
        raise ValueError('test documents required')
    seen = set(model['documents']['train'] + model['documents']['calibration'])
    if seen.intersection(r['document'] for r in held):
        raise ValueError('evaluation document overlaps fitting data')
    per_document = defaultdict(Counter)
    points = []
    misses = 0
    cases = []
    for row in held:
        dec = decode_line(model, row)
        text = ''.join(d['choice'] for d in dec)
        vote = ''.join(d['vote'] for d in dec)
        metrics = per_document[row['document']]
        metrics['characters'] += len(row['truth'])
        metrics['lines'] += 1
        texts = {**{'source/' + s: row[s] for s in model['sources']},
                 'single': row[model['baseline']], 'vote': vote, 'channel': text}
        for name, value in texts.items():
            metrics[name] += distance(value, row['truth'])
        gold, missing = labels(dec, row['truth'])
        misses += missing
        points.extend((d['weight'], d['choice'] == g) for d, g in zip(dec, gold))
        if text != row['truth'] or text != vote or text != row[model['baseline']]:
            cases.append({k:row[k] for k in ('document','line','truth')} |
                         {'channel':text,'vote':vote,'single':row[model['baseline']]})
    pooled = Counter()
    for counts in per_document.values():
        pooled.update(counts)
    if pooled['characters'] == 0:
        raise ValueError('CER requires nonempty test reference text')
    return dict(sources=model['sources'], baseline=model['baseline'], threshold=model['threshold'],
                per_document=per_document, pooled_edits=pooled,
                pooled_cer={k:v/pooled['characters'] for k,v in pooled.items()
                            if k not in ('lines','characters')},
                review=selective(points, model['threshold']), unmatched_gold=misses,
                cases=cases)
