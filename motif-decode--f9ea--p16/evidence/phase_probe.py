"""Measure the perturbation specified in phase-protocol.md against a saved model."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from motif import predict, read_data


def probe(model):
    test = [r for r in read_data(root/'data/samples.csv') if r['split']=='test' and r['source']=='recorded']
    results = []
    summary = Counter()
    for row in test:
        for shift in range(6):
            v = row['intervals_ms']
            prediction = predict(model, v[shift:]+v[:shift])['prediction']
            true = row['label']
            if true == 'unknown':
                outcome = 'unknown_rejected' if prediction == 'unknown' else 'unknown_accepted'
            elif prediction == 'unknown':
                outcome = 'known_rejected'
            else:
                outcome = 'known_correct' if true == prediction else 'known_misclassified'
            summary[outcome] += 1
            results.append(dict(group=row['group'], label=true, shift=shift, prediction=prediction))
    return dict(summary=summary, results=results)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('model', type=Path)
    args = p.parse_args()
    print(json.dumps(probe(json.loads(args.model.read_text())), indent=2))
