"""Vary one arrival in the same finite workload and find changes of finish order."""
import argparse
import csv
import sys
from itertools import groupby

from clock import compare, integer, load_json, validate
from tickcheck import check


def record(trace, request_id, costs):
    services = trace['services']
    n = len(services)
    hits = sum(req['hit'] for req in services)
    budget = trace['budget']
    busy = n*costs['RD'] + (n-hits)*costs['ACT'] + (n-hits-1)*costs['PRE']
    if budget['busy'] != busy or budget['busy'] + budget['idle'] != trace['finish']:
        raise ValueError('命令数恒等式或时间守恒式失败')
    focus = next(req for req in services if req['id'] == request_id)
    return dict(hits=hits, busy=busy, idle=budget['idle'], finish=trace['finish'],
                wait=focus['wait'], service=focus['service'], response=focus['response'])


def scan(data, request_id, first, last):
    validate(data)
    integer(first, 0, 10000, '开始时刻')
    integer(last, first, 10000, '结束时刻')
    if last-first >= 256:
        raise ValueError('每次最多逐拍复核 256 个到达时刻，可分段扫描')
    requests = list(data['requests'])
    index = next((i for i, req in enumerate(requests) if req['id'] == request_id), None)
    if index is None:
        raise ValueError(f'找不到请求 {request_id!r}')
    scenario = dict(data, requests=requests)
    for arrival in range(first, last+1):
        requests[index] = dict(requests[index], arrival=arrival)
        report = compare(scenario, with_budget=True)
        check(scenario, report)
        result = dict(arrival=arrival)
        for policy, trace in report.items():
            metrics = record(trace, request_id, data['costs'])
            result.update({f'{policy}_{k}': v for k, v in metrics.items()})
        for key in ('hits', 'busy', 'idle', 'finish'):
            result[f'delta_{key}'] = result[f'hit_first_{key}'] - result[f'fifo_{key}']
        yield result


def finish_order(row):
    delta = row['delta_finish']
    if delta < 0:
        return '命中优先较早'
    if delta > 0:
        return 'FIFO 较早'
    return '同时完成'


def show_windows(rows, request_id):
    print(f'移动 {request_id} 的到达拍，其他输入固定。差值方向为命中优先减 FIFO。')
    print('到达区间（含两端） | 最后完成次序 | 完工差范围')
    for order, group in groupby(rows, finish_order):
        points = list(group)
        delta = [row['delta_finish'] for row in points]
        print(f'{points[0]["arrival"]}…{points[-1]["arrival"]} | {order} | {min(delta):+d}…{max(delta):+d}')
    print(f'{len(rows)} 个到达时刻均已逐拍核对；使用 --csv 查看每组的忙闲和逐项等待。')


def main():
    parser = argparse.ArgumentParser(description='移动一个请求的到达时刻，逐点复核两种规则谁先完工。')
    parser.add_argument('workload', help='clock.py 的 JSON 请求表')
    parser.add_argument('id', help='唯一要调整到达时间的请求 ID')
    parser.add_argument('first', type=int)
    parser.add_argument('last', type=int, help='含端点，每段不超过 256 个整数拍')
    parser.add_argument('--csv', action='store_true', help='每拍原始数据，含该请求的排队、服务与响应')
    args = parser.parse_args()
    try:
        rows = list(scan(load_json(args.workload), args.id, args.first, args.last))
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'扫描失败：{err}\n')
    if args.csv:
        out = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    else:
        show_windows(rows, args.id)


if __name__ == '__main__':
    main()
