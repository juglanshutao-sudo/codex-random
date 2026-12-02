"""Test transfer across the five bundled Fogra black-channel reference conditions."""
import argparse
import csv
import json
from pathlib import Path
from statistics import fmean

from tint import observations
from tones import check_rows, fit, groups, inverse, predict

DATA = Path(__file__).resolve().parent / 'data'


def compare(rows):
    folds, residuals = [], []
    for held_out in groups(rows):
        training = [r for r in rows if r['group'] != held_out]
        held = [r for r in rows if r['group'] == held_out]
        model = fit(training)
        tested = []
        for patch in held:
            k, lightness = patch['k'], patch['lstar']
            predicted = predict(model['curve'], k)
            line = predict(model['baseline'], k)
            correction = inverse(model['curve'], lightness)
            distance = None
            if correction['status'] != 'unreachable':
                distance = max(0., correction['k_low'] - k, k - correction['k_high'])
            tested.append(dict(held_out=held_out, patch=patch['patch'], k=k, lstar=lightness,
                               learned_lstar=predicted, baseline_lstar=line,
                               learned_abs_error=abs(predicted-lightness),
                               baseline_abs_error=abs(line-lightness),
                               inverse_status=correction['status'], k_low=correction['k_low'],
                               k_high=correction['k_high'], inverse_distance_k=distance))
        distances = [r['inverse_distance_k'] for r in tested if r['inverse_distance_k'] is not None]
        learned = fmean(r['learned_abs_error'] for r in tested)
        baseline = fmean(r['baseline_abs_error'] for r in tested)
        folds.append(dict(held_out=held_out, training_groups=' '.join(model['groups']),
                          patches=len(tested), selected_limit=model['selected_limit'],
                          fitted_knots=len(model['curve']), learned_mae=learned, baseline_mae=baseline,
                          paired_mae_difference=learned-baseline,
                          learned_max_abs=max(r['learned_abs_error'] for r in tested),
                          reachable=len(distances), unreachable=len(tested)-len(distances),
                          reachable_mean_distance_k=fmean(distances) if distances else None))
        residuals.extend(tested)
    return folds, residuals


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    rows = check_rows(observations(DATA/'fogra-train.csv') + observations(DATA/'fogra-holdout.csv'))
    folds, residuals = compare(rows)
    report = dict(outer_unit='Fogra reference print condition', inner_selection='leave one training condition out',
                  groups=len(folds), patches=len(residuals),
                  learned_macro_mae=fmean(r['learned_mae'] for r in folds),
                  baseline_macro_mae=fmean(r['baseline_mae'] for r in folds),
                  conditions_with_lower_mae=sum(r['paired_mae_difference'] < 0 for r in folds),
                  unreachable_inverse_queries=sum(r['unreachable'] for r in folds))
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out/'conditions.csv', folds)
    write_csv(args.out/'patches.csv', residuals)
    (args.out/'summary.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
