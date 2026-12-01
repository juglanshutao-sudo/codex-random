"""Local evaluation and explanation of an SMS multinomial baseline."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import sys
from unicodedata import normalize as unicode_normalize
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile


UCI_URL = 'https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip'
UCI_SHA256 = '1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3'
LABELS = ('ham', 'spam')


def normalize(message):
    text = unicode_normalize('NFKC', message).casefold()
    return tuple(re.findall(r'[^\W\d_]+|[0-9]+', re.sub(r'\d+', '0', text)))


def parse_rows(text):
    rows = []
    for number, line in enumerate(text.removeprefix('\ufeff').split('\n'), 1):
        if not line.strip():
            continue
        label, separator, message = line.rstrip('\r').partition('\t')
        if not separator or label not in LABELS or not message.strip():
            raise ValueError(f'invalid labeled row {number}; use ham or spam followed by a tab')
        rows.append((label, message))
    return rows


def make_splits(rows, seed):
    groups = defaultdict(dict)
    for label, message in rows:
        groups[normalize(message)].setdefault(label, message)
    strata = {label: [] for label in LABELS}
    conflicts = 0
    for key, choices in groups.items():
        if len(choices) != 1:
            conflicts += 1
            continue
        label, message = next(iter(choices.items()))
        digest = sha256(json.dumps([seed, key], ensure_ascii=False).encode()).digest()
        strata[label].append((digest, key, message))
    parts = [[], [], []]
    for label, members in strata.items():
        members.sort()
        size = len(members) // 5
        for part, selected in zip(parts, (members[2 * size:], members[:size], members[size:2 * size])):
            part.extend((label, message) for _, _, message in selected)
    return parts, {
        'rows': len(rows),
        'normalized_groups': len(groups),
        'retained_groups': len(groups) - conflicts,
        'conflicting_groups': conflicts,
    }


@dataclass(frozen=True)
class Model:
    prior: float
    weights: dict[str, float]


def fit(rows):
    documents = Counter()
    tokens = {label: Counter() for label in LABELS}
    for label, message in rows:
        documents[label] += 1
        tokens[label].update(normalize(message))
    if not all(documents[label] for label in LABELS):
        raise ValueError('training needs both classes')
    vocabulary = tokens['ham'].keys() | tokens['spam'].keys()
    denominators = {label: sum(tokens[label].values()) + len(vocabulary) for label in LABELS}
    weights = {
        term: math.log((tokens['spam'][term] + 1) / denominators['spam'])
        - math.log((tokens['ham'][term] + 1) / denominators['ham'])
        for term in vocabulary
    }
    return Model(math.log(documents['spam'] / documents['ham']), weights)


def sigmoid(x):
    if x >= 0:
        return 1 / (1 + math.exp(-x))
    z = math.exp(x)
    return z / (1 + z)


def calibration_score(score):
    return max(-60., min(60., score))


def predict(model, message, calibration=None):
    words = Counter(normalize(message))
    contributions = [
        {'token': word, 'count': count, 'log_odds': count * model.weights[word]}
        for word, count in words.items() if word in model.weights
    ]
    contributions.sort(key=lambda item: (-abs(item['log_odds']), item['token']))
    raw = model.prior + math.fsum(item['log_odds'] for item in contributions)
    calibrated_logit = raw
    if calibration is not None:
        slope, intercept = calibration
        calibrated_logit = slope * calibration_score(raw) + intercept
    return {
        'prior_log_odds': model.prior,
        'raw_log_odds': raw,
        'raw_probability': sigmoid(raw),
        'calibrated_log_odds': calibrated_logit,
        'calibrated_probability': sigmoid(calibrated_logit),
        'contributions': contributions,
        'unseen_count': sum(count for word, count in words.items() if word not in model.weights),
    }


def fit_calibration(scores):
    """Two-parameter ridge logistic calibration with damped Newton updates."""
    # Clip only calibration inputs to bound curvature for unusually long messages.
    score_pairs = [(calibration_score(score), y) for score, y in scores]
    ridge = 1.
    a, b = 1., 0.

    def objective(slope, bias):
        z = [(slope * x + bias, y) for x, y in score_pairs]
        return sum(max(v, 0.) + math.log1p(math.exp(-abs(v))) - y * v for v, y in z) + ridge * (slope**2 + bias**2) / 2

    for _ in range(80):
        ga, gb = ridge * a, ridge * b
        aa, ab, bb = ridge, 0., ridge
        for x, y in score_pairs:
            p = sigmoid(a * x + b)
            w = p * (1 - p)
            ga += (p - y) * x
            gb += p - y
            aa += w * x * x
            ab += w * x
            bb += w
        if math.hypot(ga, gb) < 1e-7:
            break
        determinant = aa * bb - ab * ab
        da, db = (bb * ga - ab * gb) / determinant, (aa * gb - ab * ga) / determinant
        before = objective(a, b)
        step = 1.
        while step >= 2**-20:
            an, bn = a - step * da, b - step * db
            if objective(an, bn) < before:
                a, b = an, bn
                break
            step /= 2
        else:
            break
    return a, b


def log_loss(score, label):
    signed = -score if label else score
    return max(signed, 0.) + math.log1p(math.exp(-abs(signed)))


def metrics(probs, threshold=0.5):
    bins = [{'count': 0, 'sum_probability': 0., 'spam_count': 0} for _ in range(10)]
    confusion = dict(tp=0, fp=0, tn=0, fn=0)
    for p, y, _ in probs:
        key = ('t' if (p >= threshold) == bool(y) else 'f') + ('p' if p >= threshold else 'n')
        confusion[key] += 1
        bin_record = bins[min(9, int(p * 10))]
        bin_record['count'] += 1
        bin_record['sum_probability'] += p
        bin_record['spam_count'] += y
    return {
        'confusion': confusion,
        'brier': math.fsum((p - y)**2 for p, y, _ in probs) / len(probs),
        'log_loss': math.fsum(log_loss(score, y) for _, y, score in probs) / len(probs),
        'ece_10': sum(abs(record['sum_probability'] - record['spam_count']) for record in bins) / len(probs),
        'bins': bins,
    }


def evaluate(rows, seed):
    (training, validation, test), counts = make_splits(rows, seed)
    if any({label for label, _ in part} != set(LABELS) for part in (training, validation, test)):
        raise ValueError('need at least five distinct, non-conflicting groups per class')
    model = fit(training)
    validation_scores = [(predict(model, msg)['raw_log_odds'], int(label == 'spam')) for label, msg in validation]
    a, b = fit_calibration(validation_scores)
    scored = [(predict(model, msg, (a, b)), int(label == 'spam')) for label, msg in test]
    baseline = sum(label == 'spam' for label, _ in training) / len(training)
    result = {
        'seed': seed,
        'grouping': counts,
        'splits': [len(training), len(validation), len(test)],
        'spam_by_split': [sum(label == 'spam' for label, _ in part) for part in (training, validation, test)],
        'calibration': {'slope': a, 'intercept': b},
        'majority_prior': metrics([(baseline, y, model.prior) for _, y in scored]),
        'raw': metrics([(record['raw_probability'], y, record['raw_log_odds']) for record, y in scored]),
        'calibrated': metrics([(record['calibrated_probability'], y, record['calibrated_log_odds']) for record, y in scored]),
    }
    return result, model, (a, b)


def uci_rows(path):
    if path is None:
        with urlopen(UCI_URL, timeout=30) as response:
            archive = response.read(1_000_000)
    else:
        with path.open('rb') as local:
            archive = local.read(1_000_000)
    if sha256(archive).hexdigest() != UCI_SHA256:
        raise ValueError('public data ZIP SHA-256 mismatch')
    with ZipFile(BytesIO(archive)) as bundle:
        return parse_rows(bundle.read('SMSSpamCollection').decode('utf-8'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--uci', action='store_true', help='download verified public data into memory')
    source.add_argument('--uci-zip', type=Path, help='read verified ZIP from disk')
    source.add_argument('--tsv', type=Path, help='read UTF-8 labeled TSV')
    parser.add_argument('--seed', default='letter-review-v1')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--mistakes', action='store_true', help='list held-out classification mistakes without text')
    mode.add_argument('--explain', action='store_true', help='explain one message read from stdin; output includes tokens')
    args = parser.parse_args(argv)
    try:
        rows = parse_rows(args.tsv.read_text(encoding='utf-8')) if args.tsv else uci_rows(args.uci_zip)
        result, model, calibration = evaluate(rows, args.seed)
        if args.explain:
            message = sys.stdin.read(20_001)
            if not message.strip() or len(message) > 20_000:
                raise ValueError('enter a message of 1 to 20000 characters')
            result = predict(model, message, calibration)
        if args.mistakes:
            (_, _, test), _ = make_splits(rows, args.seed)
            errors = []
            for index, (label, message) in enumerate(test, 1):
                score = predict(model, message, calibration)
                raw = score['raw_probability']
                adjusted = score['calibrated_probability']
                is_spam = label == 'spam'
                if (raw >= .5) != is_spam or (adjusted >= .5) != is_spam:
                    errors.append({'test_index': index, 'expected_label': label,
                                   'raw_probability': raw, 'calibrated_probability': adjusted})
            result = {'seed': args.seed, 'test_rows': len(test), 'mistakes': errors}
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, BadZipFile) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    main()
