"""从列出的设计参数重新生成完整实验表。"""
import argparse
import csv
import json
from fractions import Fraction as F
from itertools import product
from math import comb
from pathlib import Path

from fare_hold import best_holds, curve, evaluate, pooled, read_case, tail_hold

SHAPES = {
    'point': {4: 1},
    'binomial': {d: comb(8, d) for d in range(9)},
    'burst': {0: 1, 8: 1},
}
CAPACITIES = [0, 2, 4, 6, 8, 12]
LOW_FARES = [1, 2, 4, 5, 6, 8, 9]
ACCURACIES = [F(n, 20) for n in range(21)]


def save_csv(path, rows):
    iterator = iter(rows)
    first = next(iterator)
    with path.open('w', encoding='utf-8', newline='') as stream:
        out = csv.DictWriter(stream, first.keys(), lineterminator='\n')
        out.writeheader()
        out.writerow(first)
        out.writerows(iterator)


def case_for(c, low, states):
    return read_case(dict(capacity=c, low=low, high=10, states=states))


def shape_rows():
    for c, low, fit, truth in product(CAPACITIES, LOW_FARES, SHAPES, SHAPES):
        state = dict(name='all', mass=1, forecast=SHAPES[fit], truth=SHAPES[truth])
        case = case_for(c, low, [state])
        result = evaluate(case)['policy']
        upper = evaluate(case, 'upper')['policy']['forecast_pooled']
        row = dict(capacity=c, low=low, high=10, forecast=fit, truth=truth)
        for method in ('fcfs', 'forecast_mean', 'forecast_pooled', 'oracle_fixed'):
            policy = result[method]
            row[f'{method}_hold'] = policy['holds'][0]
            row[f'{method}_revenue'] = policy['revenue']
        row['forecast_regret'] = result['forecast_pooled']['regret_to_informed']
        row['forecast_gain_over_mean'] = result['forecast_pooled']['revenue'] - result['forecast_mean']['revenue']
        row['upper_tie_hold'] = upper['holds'][0]
        row['upper_tie_revenue'] = upper['revenue']
        row['upper_tie_regret'] = upper['regret_to_informed']
        yield row


def true_curves():
    for c, low, shape in product(CAPACITIES, LOW_FARES, SHAPES):
        state = dict(name='all', mass=1, forecast=SHAPES[shape], truth=SHAPES[shape])
        case = case_for(c, low, [state])
        prob = case.states[0].truth
        values = curve(case, prob)
        for h, value in enumerate(values):
            tail = sum(p for d, p in prob.items() if d >= h)
            delta = '' if h == 0 else values[h] - values[h-1]
            yield dict(capacity=c, low=low, high=10, truth=shape, hold=h, revenue=value,
                       tail=tail, delta=delta, optimal=int(value == max(values)))


def signal_case(fit, truth, c=8, low=4):
    # 先抽取等概率的标志，匹配率 a 决定每个标志内的高需求概率。
    states = []
    for name, p, t in [('quiet', 1-fit, 1-truth), ('busy', fit, truth)]:
        states.append(dict(name=name, mass=1, forecast={0: 1-p, 8: p}, truth={0: 1-t, 8: t}))
    return case_for(c, low, states)


def signal_rows():
    for fit, truth in product(ACCURACIES, repeat=2):
        case = signal_case(fit, truth)
        result = evaluate(case)
        upper = evaluate(case, 'upper')
        policy = result['policy']
        yield dict(forecast_accuracy=fit, truth_accuracy=truth,
                   hold_quiet=policy['forecast_conditioned']['holds'][0],
                   hold_busy=policy['forecast_conditioned']['holds'][1],
                   oracle_quiet=policy['oracle_conditioned']['holds'][0],
                   oracle_busy=policy['oracle_conditioned']['holds'][1],
                   fitted_revenue=policy['forecast_conditioned']['revenue'],
                   best_fixed=policy['oracle_fixed']['revenue'],
                   best_conditioned=policy['oracle_conditioned']['revenue'],
                   information=result['information_value'],
                   cost=result['conditional_misspecification_cost'],
                   net=result['conditional_gain_vs_best_fixed'],
                   upper_tie_net=upper['conditional_gain_vs_best_fixed'])


def check():
    """穷举全部 4 点小直方图，闭式尾概率对照逐项求和收益枚举。"""
    tested = 0
    for weights in product(range(3), repeat=4):
        if not any(weights):
            continue
        hist = dict(enumerate(weights))
        for c, low in product(range(5), (0, 2, 4, 5, 6, 8, 10)):
            case = case_for(c, low, [dict(name='test', mass=1, forecast=hist, truth=hist)])
            prob = pooled(case, 'truth')
            values = curve(case, prob)
            assert tail_hold(case, prob) == best_holds(values)[0], (weights, c, low)
            assert tail_hold(case, prob, 'upper') == best_holds(values)[-1], (weights, c, low)
            for k in range(1, len(values)):
                assert values[k] - values[k-1] == case.high * sum(p for d,p in prob.items() if d>=k) - case.low
            tested += 1
    return tested


def run(out):
    out.mkdir(exist_ok=True, parents=True)
    shapes = list(shape_rows())
    signals = list(signal_rows())
    curves = list(true_curves())
    checked = check()
    for row in signals:
        assert row['information'] >= 0 and row['cost'] >= 0
        assert row['net'] == row['fitted_revenue'] - row['best_fixed']
    assert all(r['forecast_regret'] == 0 for r in shapes if r['forecast'] == r['truth'])
    save_csv(out/'shape_grid.csv', shapes)
    save_csv(out/'curves.csv', curves)
    save_csv(out/'signal_grid.csv', signals)
    summary = dict(shape_rows=len(shapes), curve_points=len(curves), signal_rows=len(signals),
                   exhaustive_cases=checked, wrong_shape_losses=sum(r['forecast_regret']>0 for r in shapes),
                   worse_than_mean=sum(r['forecast_gain_over_mean']<0 for r in shapes),
                   max_shape_regret=str(max(r['forecast_regret'] for r in shapes)),
                   signal_negative_net=sum(r['net']<0 for r in signals),
                   upper_tie_shape_losses=sum(r['upper_tie_regret']>0 for r in shapes),
                   changed_true_revenues=sum(r['upper_tie_revenue']!=r['forecast_pooled_revenue'] for r in shapes),
                   upper_tie_signal_negative_net=sum(r['upper_tie_net']<0 for r in signals))
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=Path(__file__).parent/'evidence')
    run(parser.parse_args().out)
