"""Interpolated byte trigram language models with document-held-out selection."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from math import log2
import re
import unicodedata


def normalized(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def label_ok(label):
    return isinstance(label, str) and re.fullmatch(r'[a-z][a-z0-9-]{0,31}', label)


def digest(text):
    return sha256(text.encode('utf-8')).hexdigest()


def documents(path):
    docs = []
    with path.open(encoding='utf-8', newline='\n') as stream:
        for number, raw in enumerate(stream, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
                if not isinstance(row, dict) or not isinstance(row.get('id'), str) or not row['id'].strip():
                    raise ValueError('a nonempty document id is required')
                if not label_ok(row.get('lang')):
                    raise ValueError('invalid language tag')
                passages = row.get('passages')
                if not isinstance(passages, list) or not passages or not all(isinstance(p, str) and normalized(p) for p in passages):
                    raise ValueError('expected a nonempty list of nonblank passages')
                docs.append(row)
            except ValueError as error:
                raise ValueError(f'{path}, line {number}: {error}') from None
    if not docs:
        raise ValueError(f'{path}: empty document set')
    return docs


def ledger(docs, earlier=None):
    old = earlier or {'ids': [], 'hashes': []}
    ids, hashes = set(old['ids']), set(old['hashes'])
    for doc in docs:
        identifier = doc['id']
        if identifier in ids:
            raise ValueError(f'duplicate or overlapping document id: {identifier}')
        ids.add(identifier)
        for text in doc['passages']:
            fingerprint = digest(normalized(text))
            if fingerprint in hashes:
                raise ValueError(f'duplicate normalized passage in document {identifier}')
            hashes.add(fingerprint)
    return {'ids': sorted(ids), 'hashes': sorted(hashes)}


def fit(train):
    tables = {}
    for doc in train:
        lang = doc['lang']
        if lang in {'und', 'mul'}:
            raise ValueError('und and mul are review targets, not training languages')
        grams = tables.setdefault(lang, defaultdict(Counter))
        for passage in doc['passages']:
            seq = normalized(passage).encode('utf-8')
            for i, byte in enumerate(seq):
                for size in range(min(2, i) + 1):
                    grams[seq[i-size:i].hex()][str(byte)] += 1
    if len(tables) < 2:
        raise ValueError('supply at least two training languages')
    return tables


class Detector:
    def __init__(self, tables):
        self.tables = {}
        for lang, grams in tables.items():
            self.tables[lang] = {bytes.fromhex(ctx): (sum(counts.values()), {int(k): v for k, v in counts.items()})
                                 for ctx, counts in grams.items()}

    def score(self, text):
        clean = normalized(text)
        seq = clean.encode('utf-8')
        if not seq:
            raise ValueError('a nonblank segment is required')
        bits = {}
        for lang, grams in self.tables.items():
            loss = 0
            for i, byte in enumerate(seq):
                total, bins = grams[b'']
                p = (bins.get(byte, 0) + 0.5) / (total + 128)
                for size in range(1, min(i, 2) + 1):
                    pair = grams.get(seq[i-size:i])
                    if pair:
                        context_total, counts = pair
                        p = (counts.get(byte, 0) + 8 * p) / (context_total + 8)
                loss -= log2(p)
            bits[lang] = loss / len(seq)
        rank = sorted(bits, key=lambda lang: (bits[lang], lang))
        best, second = rank[:2]
        return {'best': best, 'second': second, 'bits_per_byte': bits,
                'margin': bits[second] - bits[best], 'letters': sum(c.isalpha() for c in clean),
                'bytes': len(seq)}


def rejection(score, rule):
    rule = rule.get('by_language', {}).get(score['best'], rule)
    reasons = []
    if score['letters'] < rule['min_letters']:
        reasons.append('short')
    if score['margin'] <= rule['min_margin']:
        reasons.append('close')
    if score['bits_per_byte'][score['best']] > rule['max_bits']:
        reasons.append('poor_fit')
    return reasons


def scored(detector, docs):
    return [(d['id'], d['lang'], detector.score(p)) for d in docs for p in d['passages']]


def calibrate(rows, labels, precision, policy='pooled'):
    if not (0 < precision <= 1):
        raise ValueError('target precision must lie in (0, 1]')
    observed = {gold for _, gold, _ in rows}
    if not set(labels) <= observed:
        raise ValueError('calibration needs a document for each training language')
    if not observed.intersection({'und', 'mul'}):
        raise ValueError('include und or mul calibration examples for abstention')
    if observed - set(labels) - {'und', 'mul'}:
        raise ValueError('untrained calibration language: use und for unsupported languages')
    common = best_rule(rows, precision)
    if common is None:
        raise ValueError('no candidate rule meets target precision with a nonempty accepted set')
    if policy == 'pooled':
        return common

    # A per-winner gate needs evidence for correct and incorrect predictions in
    # independent documents. Sparse groups inherit the common calibration.
    overrides = {}
    for lang in sorted(labels):
        group = [(doc, gold, s) for doc, gold, s in rows if s['best'] == lang]
        hits = {doc for doc, gold, _ in group if gold == lang}
        misses = {doc for doc, gold, _ in group if gold != lang}
        if len(hits) < 3 or len(misses) < 2:
            continue
        candidate = best_rule(group, precision)
        if candidate is not None:
            overrides[lang] = candidate
    if overrides:
        extended = {**common, 'by_language': overrides}
        before = measured(rows, common, labels)
        after = measured(rows, extended, labels)
        if ((after['precision_accepted'] or 0) >= precision
                and after['correct_accepted'] > before['correct_accepted']):
            return extended
    return common


def best_rule(rows, precision):
    winner, chosen = None, None
    for letters, margin, ceiling in product((4, 8, 12, 16, 24), (0, .05, .125, .25, .5, .75, 1, 1.25, 1.5, 2),
                                             (3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8)):
        rule = {'min_letters': letters, 'min_margin': margin, 'max_bits': ceiling}
        kept = [(gold, s['best']) for _, gold, s in rows if not rejection(s, rule)]
        correct = sum(gold == pred for gold, pred in kept)
        if kept and correct / len(kept) >= precision:
            # Maximize correct answers, then reduce mistakes; ties prefer lower
            # minimum evidence and the most accommodating ceiling.
            rank = (correct, correct - len(kept), -letters, -margin, ceiling)
            if winner is None or rank > winner:
                winner, chosen = rank, rule
    return chosen


def measured(rows, rule, labels):
    confusion = defaultdict(Counter)
    known = raw_correct = accepted = correct = outside = outside_rejected = 0
    for _, gold, score in rows:
        if gold not in set(labels) | {'und', 'mul'}:
            raise ValueError(f'untrained evaluation language {gold}: use und for unsupported languages')
        prediction = None if rejection(score, rule) else score['best']
        confusion[gold][prediction or 'ABSTAIN'] += 1
        raw_correct += gold == score['best']
        known += gold in labels
        outside += gold not in labels
        outside_rejected += gold not in labels and prediction is None
        accepted += prediction is not None
        correct += prediction == gold
    ratio = lambda a, b: a / b if b else None
    return {'documents': len({d for d, _, _ in rows}), 'segments': len(rows), 'accepted': accepted,
            'correct_accepted': correct, 'coverage': ratio(accepted, len(rows)),
            'precision_accepted': ratio(correct, accepted), 'raw_accuracy_on_known': ratio(raw_correct, known),
            'out_of_scope': outside, 'out_of_scope_rejected': outside_rejected, 'confusion': confusion}
