"""A serial open-row memory-bank teaching clock. Run with --help."""
import argparse
import json
import sys
from pathlib import Path


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'重复字段 {key!r}')
        result[key] = value
    return result


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_fields)


def fields(value, expected, scope):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError(f'{scope} 需要且仅接受字段 {", ".join(expected)}')


def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{name} 须为 {low} 至 {high} 的整数')


def validate(data):
    fields(data, ('costs', 'requests'), '输入')
    fields(data['costs'], ('ACT', 'PRE', 'RD'), 'costs')
    for cmd, value in data['costs'].items():
        integer(value, 1, 64, cmd)
    requests = data['requests']
    if type(requests) is not list or not 1 <= len(requests) <= 128:
        raise ValueError('requests 须为含 1 至 128 项的数组')
    seen = set()
    for i, req in enumerate(requests):
        scope = f'requests[{i}]'
        fields(req, ('id', 'row', 'arrival'), scope)
        for key in ('id', 'row'):
            label = req[key]
            if (type(label) is not str or not 1 <= len(label) <= 32
                    or label != label.strip() or not label.isprintable()):
                raise ValueError(f'{scope}.{key} 须为 1 至 32 个可打印字符，首尾无空格')
        if req['id'] in seen:
            raise ValueError(f'{scope}.id 重复 {req["id"]!r}')
        seen.add(req['id'])
        integer(req['arrival'], 0, 10000, f'{scope}.arrival')
    return data


def simulate(data, policy):
    """Reserve a complete command chain at each decision boundary."""
    requests = sorted(data['requests'], key=lambda r: r['arrival'])
    costs = data['costs']
    now, index = 0, 0
    opened = None
    queue, events, services = [], [], []
    while index < len(requests) or queue:
        if not queue:
            now = max(now, requests[index]['arrival'])
        while index < len(requests) and requests[index]['arrival'] <= now:
            queue.append(requests[index])
            index += 1
        selected = 0
        if policy == 'hit_first':
            selected = next((i for i, r in enumerate(queue) if r['row'] == opened), 0)
        passed = [r['id'] for r in queue[:selected]]
        req = queue.pop(selected)
        target, start = req['row'], now
        before = opened
        path = []
        if before != target:
            if before is not None:
                path.append(('PRE', before))
            path.append(('ACT', target))
        path.append(('RD', target))
        for op, row in path:
            end = now + costs[op]
            events.append(dict(id=req['id'], op=op, row=row, start=now, end=end))
            now = end
        opened = target
        services.append(dict(id=req['id'], row=target, arrival=req['arrival'],
                             open_before=before, hit=before == target, passed=passed,
                             start=start, end=now, wait=start-req['arrival'],
                             service=now-start, response=now-req['arrival']))
    return dict(services=services, commands=events, finish=now)


def time_budget(trace):
    gaps = []
    last, row = 0, None
    for req in trace['services']:
        if req['start'] > last:
            gaps.append(dict(start=last, end=req['start'], open_row=row))
        last, row = req['end'], req['row']
    busy = sum(c['end'] - c['start'] for c in trace['commands'])
    return dict(busy=busy, idle=sum(g['end'] - g['start'] for g in gaps), gaps=gaps)


def compare(data, with_budget=False):
    report = {policy: simulate(data, policy) for policy in ('fifo', 'hit_first')}
    if with_budget:
        for trace in report.values():
            trace['budget'] = time_budget(trace)
    return report


def display(report, focus=None):
    print('开行时钟  |  时间单位：拍  |  命令区间 [起, 终)')
    for policy, label in [('fifo', '队首先服务'), ('hit_first', '开行命中优先')]:
        trace = report[policy]
        services = trace['services']
        print(f'\n{label}  ·  最后完成 {trace["finish"]}  ·  命中 {sum(r["hit"] for r in services)}/{len(services)}  ·  命令 {len(trace["commands"])}')
        print('  完成次序  ' + ' → '.join(f'{r["id"]}@{r["end"]}' for r in services))
        if 'budget' in trace:
            budget = trace['budget']
            print(f'  时钟拆解  忙 {budget["busy"]} + 闲 {budget["idle"]} = 最后完成 {trace["finish"]}')
        last = 0
        for r in services:
            if r['start'] > last:
                row_note = ''
                if 'budget' in trace:
                    row_note = ('  银行关闭' if r['open_before'] is None
                                else f'  保持开行 {r["open_before"]}')
                print(f'    [{last},{r["start"]}) 空闲{row_note}')
            events = [e for e in trace['commands'] if e['id'] == r['id']]
            commands = '  '.join(f'{e["op"]}({e["row"]})[{e["start"]},{e["end"]})' for e in events)
            print(f'    {r["id"]}  到达 {r["arrival"]}  排队 {r["wait"]}  服务 {r["service"]}  响应 {r["response"]}  |  {commands}')
            last = r['end']
    if 'budget' in report['fifo']:
        old_budget, new_budget = [t['budget'] for t in report.values()]
        busy_change = new_budget['busy'] - old_budget['busy']
        idle_change = new_budget['idle'] - old_budget['idle']
        print(f'\n命中优先相对 FIFO  ·  忙时差 {busy_change:+d} + 空闲差 {idle_change:+d} = 最后完成差 {busy_change+idle_change:+d}')
    if focus is not None:
        old, new = [next(r for r in report[key]['services'] if r['id'] == focus)
                    for key in ('fifo', 'hit_first')]
        print(f'\n跟踪 {focus}  ·  开始 {old["start"]} → {new["start"]}  ·  排队 {old["wait"]} → {new["wait"]} ({new["wait"]-old["wait"]:+d})')
        if 'budget' in report['fifo']:
            print(f'  服务 {old["service"]} → {new["service"]}  ·  响应 {old["response"]} → {new["response"]}  ·  完成 {old["end"]} → {new["end"]}')
        passed = [r for r in report['hit_first']['services'] if focus in r['passed']]
        if not passed:
            print('  等待期间没有较晚请求优先命中。')
        for r in passed:
            print(f'  t={r["start"]}  开行 {r["open_before"]}  ·  {r["id"]} 命中并越过 {focus}')


def main():
    parser = argparse.ArgumentParser(description='在相同输入上比较两种只读单银行调度规则。')
    parser.add_argument('workload', help='UTF-8 JSON 请求表')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--focus', metavar='ID', help='跟踪一项请求在两种规则下的排队与越过事件')
    output.add_argument('--json', action='store_true', help='将完整的双策略轨迹写到标准输出')
    parser.add_argument('--budget', action='store_true',
                        help='加列忙时、空闲、保持的开行与完工差。可与 --json 或 --focus 合用')
    args = parser.parse_args()
    try:
        data = validate(load_json(args.workload))
        if args.focus is not None and not any(r['id'] == args.focus for r in data['requests']):
            raise ValueError(f'找不到请求 {args.focus!r}')
        report = compare(data, args.budget)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            display(report, args.focus)
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'输入错误：{err}\n')


if __name__ == '__main__':
    main()
