"""Independently consume one clock tick at a time; attest a saved dual trace."""
import argparse
import json
from collections import defaultdict
from clock import load_json, validate


def replay(data, policy):
    arrivals = defaultdict(list)
    for req in data['requests']:
        arrivals[req['arrival']].append(req)
    tick, left = 0, 0
    row = None
    waiting, completed, issued = [], [], []
    active = None
    # Command completion updates the row register before the same tick's arbitration.
    while len(completed) < len(data['requests']):
        if left:
            left -= 1
            if left == 0:
                if op == 'PRE':
                    row = None
                elif op == 'ACT':
                    row = active['row']
                else:
                    active.update(end=tick, wait=active['start']-active['arrival'],
                                  service=tick-active['start'], response=tick-active['arrival'])
                    completed.append(active)
                    active = None
        waiting.extend(arrivals.get(tick, ()))
        if active is None and waiting:
            choice = waiting[0]
            if policy == 'hit_first' and row is not None:
                for candidate in waiting:
                    if candidate['row'] == row:
                        choice = candidate
                        break
            overtaken = []
            for older in waiting:
                if older is choice:
                    break
                overtaken.append(older['id'])
            waiting.remove(choice)
            active = dict(choice, start=tick, open_before=row, hit=row == choice['row'],
                          passed=overtaken)
        if active and left == 0:
            if row is None:
                op, operand = 'ACT', active['row']
            elif row != active['row']:
                op, operand = 'PRE', row
            else:
                op, operand = 'RD', row
            left = data['costs'][op]
            issued.append(dict(id=active['id'], row=operand, op=op, start=tick, end=tick+left))
        tick += 1
    return dict(finish=tick-1, commands=issued, services=completed)


def strict_equal(left, right):
    # Python equality treats 1 and True as equal. JSON encodings distinguish them.
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def check(data, trace):
    if type(trace) is not dict or trace.keys() != {'fifo', 'hit_first'}:
        raise ValueError('需要 fifo、hit_first 两份轨迹')
    for policy in ('fifo', 'hit_first'):
        expected = replay(data, policy)
        observed = trace[policy]
        if type(observed) is not dict or observed.keys() != expected.keys():
            raise ValueError(f'{policy} 轨迹字段不完整或多余')
        for key, value in expected.items():
            if strict_equal(observed[key], value):
                continue
            if isinstance(value, list) and isinstance(observed[key], list):
                for i, (actual, target) in enumerate(zip(observed[key], value)):
                    if not strict_equal(actual, target):
                        raise ValueError(f'{policy}.{key}[{i}] 逐拍预期 {target!r}，读到 {actual!r}')
            raise ValueError(f'{policy}.{key} 与逐拍复算不一致')


def main():
    parser = argparse.ArgumentParser(description='由输入逐拍重放并核对保存的两个策略轨迹。')
    parser.add_argument('workload')
    parser.add_argument('trace')
    args = parser.parse_args()
    try:
        data = validate(load_json(args.workload))
        check(data, load_json(args.trace))
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'复核失败：{err}\n')
    print(f'通过：{len(data["requests"])} 项请求 × 2 种策略，命令边界、打开行、越过记录与全部逐项时钟吻合。')


if __name__ == '__main__':
    main()
