"""离散两档票价的保护政策；仅用标准库，金额与概率均用有理数。"""
import argparse
import json
import sys
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path


def number(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} 必须为有理数')
    try:
        return F(str(value))
    except (ValueError, ZeroDivisionError) as err:
        raise ValueError(f'{name} 必须为有理数') from err


def distribution(weights):
    if not isinstance(weights, dict) or not weights:
        raise ValueError('需求权重必须为非空对象')
    data = {}
    for label, raw in weights.items():
        if not str(label).isascii() or not str(label).isdigit():
            raise ValueError('需求必须是非负整数')
        demand = int(label)
        if demand in data:
            raise ValueError('需求取值重复')
        weight = number(raw, '需求权重')
        if weight < 0:
            raise ValueError('需求权重必须非负')
        data[demand] = weight
    total = sum(data.values())
    if not total:
        raise ValueError('至少一个正需求权重')
    return {d: w / total for d, w in data.items() if w}


@dataclass(frozen=True)
class State:
    name: str
    mass: F
    forecast: dict
    truth: dict


@dataclass(frozen=True)
class Case:
    title: str
    capacity: int
    low: F
    high: F
    states: tuple


def read_case(raw):
    if not isinstance(raw, dict):
        raise ValueError('案例须为对象')
    c = raw['capacity']
    if type(c) is not int or c < 0:
        raise ValueError('容量必须为非负整数')
    low, high = (number(raw[field], field) for field in ('low', 'high'))
    if not (0 <= low <= high and high > 0):
        raise ValueError('票价须满足 0 ≤ 低价 ≤ 高价，且高价为正')
    if not isinstance(raw['states'], list) or not raw['states']:
        raise ValueError('需要至少一种可观测状态')
    states = []
    names = set()
    for row in raw['states']:
        if not isinstance(row, dict):
            raise ValueError('状态须为对象')
        name = row['name']
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError('状态名称须非空且唯一')
        names.add(name)
        mass = number(row['mass'], '状态权重')
        if mass <= 0:
            raise ValueError('状态权重必须为正')
        states.append(State(name, mass, distribution(row['forecast']), distribution(row['truth'])))
    total = sum(s.mass for s in states)
    return Case(str(raw.get('title', '订座实验')), c, low, high,
                tuple(State(s.name, s.mass/total, s.forecast, s.truth) for s in states))


def pooled(case, field):
    mixture = {}
    for state in case.states:
        for d, prob in getattr(state, field).items():
            mixture[d] = mixture.get(d, 0) + state.mass * prob
    return mixture


def revenue(case, prob, hold):
    return case.low * (case.capacity - hold) + case.high * sum(
        p * min(d, hold) for d, p in prob.items())


def curve(case, prob):
    return [revenue(case, prob, h) for h in range(case.capacity + 1)]


def tail_hold(case, prob, tie="lower"):
    """在首个负边际停止；零边际是否继续由平手约定决定。"""
    surviving = F(1)
    for k in range(1, case.capacity + 1):
        surviving -= prob.get(k - 1, 0)
        marginal = case.high * surviving - case.low
        if marginal < 0 or (marginal == 0 and tie == 'lower'):
            return k - 1
    return case.capacity


def mean_hold(case, prob):
    mean = sum(d*p for d, p in prob.items())
    return min(case.capacity, int(mean + F(1, 2)))


def best_holds(values):
    best = max(values)
    return [q for q, value in enumerate(values) if value == best]


def evaluate(case, tie="lower"):
    if tie not in ("lower", "upper"):
        raise ValueError("tie 须为 lower 或 upper")
    mix = pooled(case, 'truth')
    predicted_mix = pooled(case, 'forecast')
    curves = [curve(case, s.truth) for s in case.states]
    fixed_opt = best_holds(curve(case, mix))[0]
    informed_opt = [best_holds(c)[0] for c in curves]
    policies = {
        'fcfs': [0] * len(curves),
        'forecast_mean': [mean_hold(case, predicted_mix)] * len(curves),
        'forecast_pooled': [tail_hold(case, predicted_mix, tie)] * len(curves),
        'forecast_conditioned': [tail_hold(case, s.forecast, tie) for s in case.states],
        'oracle_fixed': [fixed_opt] * len(curves),
        'oracle_conditioned': informed_opt,
    }
    expected = {
        name: sum(s.mass * c[q] for s, c, q in zip(case.states, curves, holds))
        for name, holds in policies.items()
    }
    info = expected['oracle_conditioned'] - expected['oracle_fixed']
    loss = expected['oracle_conditioned'] - expected['forecast_conditioned']
    return {
        'states': [s.name for s in case.states],
        'policy': {name: {'holds': holds, 'revenue': expected[name],
                          'regret_to_informed': expected['oracle_conditioned']-expected[name]}
                   for name, holds in policies.items()},
        'information_value': info,
        'conditional_misspecification_cost': loss,
        'conditional_gain_vs_best_fixed': info - loss,
        'true_curves_by_state': dict(zip((s.name for s in case.states), curves)),
    }


LABELS = ('先到先得', '保护预测均值', '合并预测', '分状态预测', '真实最优固定', '真实最优分状态')


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f'重复 JSON 字段 {key!r}')
        data[key] = value
    return data


def main():
    parser = argparse.ArgumentParser(description='该留几张座 · 精确比较两档订座政策')
    parser.add_argument('case', nargs='?', default=str(Path(__file__).parent/'cases'/'signal.json'))
    parser.add_argument('--json', action='store_true', help='输出含真分布收入曲线的精确分数 JSON')
    parser.add_argument('--tie', choices=('lower', 'upper'), default='lower', help='预测最优并列时取较少或较多保护席位')
    args = parser.parse_args()
    try:
        raw = json.loads(Path(args.case).read_text(encoding='utf-8'), parse_float=str, object_pairs_hook=unique_object)
        case = read_case(raw)
    except (OSError, KeyError, ValueError, TypeError) as err:
        parser.exit(2, f'案例读取失败：{err}\n')
    result = evaluate(case, args.tie)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return
    print(f'{case.title}  ·  {case.capacity} 座  ·  票价 {case.low} / {case.high}')
    print('状态顺序：' + ' / '.join(result['states']))
    print('策略          保护席数    真实期望收入    距分状态上限')
    for label, p in zip(LABELS, result['policy'].values()):
        print(f'{label}  {",".join(map(str, p["holds"])):>10}    {str(p["revenue"]):>8}    {str(p["regret_to_informed"]):>8}')
    print(f"信息价值 {result['information_value']}，预测错设代价 {result['conditional_misspecification_cost']}，"
          f"分状态预测相对最佳固定政策净增 {result['conditional_gain_vs_best_fixed']}。")


if __name__ == '__main__':
    main()
