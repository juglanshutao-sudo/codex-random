"""Run the fixed-seed UCI split sensitivity sweep; print only aggregate data."""
import json
from statistics import median

from letter_review import evaluate, uci_rows


METRICS = ('log_loss', 'brier', 'ece_10')


def sweep(rows):
    runs = []
    for number in range(1, 9):
        report, _, _ = evaluate(rows, f'sensitivity-{number:02}')
        runs.append({key: report[key] for key in
                     ('seed', 'grouping', 'splits', 'spam_by_split', 'raw', 'calibrated')})
    summary = {}
    for key in METRICS:
        changes = [run['calibrated'][key] - run['raw'][key] for run in runs]
        summary[key] = {
            'delta_min': min(changes),
            'delta_median': median(changes),
            'delta_max': max(changes),
            'splits_improved': sum(delta < 0 for delta in changes),
        }
    return {'runs': runs, 'summary': summary}


if __name__ == '__main__':
    print(json.dumps(sweep(uci_rows(None)), indent=2, allow_nan=False))
