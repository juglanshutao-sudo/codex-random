"""Single-track instruction-placement laboratory. The CLI accepts closed symbolic traces."""
import argparse
import csv
import itertools
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path


def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_key(key):
    return isinstance(key, str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,23}', key)


def unique_pairs(pairs):
    parsed = {}
    for key, value in pairs:
        require(key not in parsed, f"重复的 JSON 键 {key}")
        parsed[key] = value
    return parsed


def read_case(path):
    case = json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_pairs)
    require(isinstance(case, dict), "需要一个 JSON 对象")
    slots = case.get("slots")
    require(integer(slots, 1, 9), "slots 应为 1–9 的整数")
    code = case.get("instructions")
    require(isinstance(code, dict) and 1 <= len(code) <= slots, "指令数应在 1 与槽数之间")
    require(all(valid_key(k) and integer(v, 0, 64) for k, v in code.items()),
            "指令名须为简短 ASCII 标识符，每条额外耗时应为 0–64 整数")
    entry = next(iter(code))
    paths = case.get("paths")
    require(isinstance(paths, dict) and 1 <= len(paths) <= 16, "需 1–16 条闭合路径")
    for name, trace in paths.items():
        require(valid_key(name) and isinstance(trace, list) and 2 <= len(trace) <= 257,
                "路径需有合法名称与 2–257 个符号")
        require(all(isinstance(k, str) and k in code for k in trace), f"路径 {name} 含未定义指令")
        require(trace[0] == trace[-1] == entry, f"路径 {name} 须从入口 {entry} 起止")
    profiles = case.get("profiles")
    require(isinstance(profiles, dict) and 1 <= len(profiles) <= 16, "需 1–16 个频数配置")
    for name, freq in profiles.items():
        require(valid_key(name) and isinstance(freq, dict) and set(freq) == set(paths)
                and all(integer(v, 0, 1000000) for v in freq.values()) and sum(freq.values()) > 0,
                f"频数配置 {name} 需覆盖所有路径，且含至少一次运行")
    require(isinstance(case.get('name'), str) and 0 < len(case['name']) <= 120, "需要名称 name (1–120 字符)")
    return case


def path_edges(trace):
    return Counter(zip(trace, trace[1:]))


def weighted_edges(case, profile):
    total = Counter()
    for name, freq in case['profiles'][profile].items():
        for edge, count in path_edges(case['paths'][name]).items():
            total[edge] += freq * count
    return total


def wait(case, layout, src, dst):
    return (layout[dst] - layout[src] - 1 - case['instructions'][src]) % case['slots']


def cost(case, layout, edges):
    return sum(count * wait(case, layout, *edge) for edge, count in edges.items())


def anchored_layouts(case):
    code = tuple(case['instructions'])
    for tail in itertools.permutations(range(1, case['slots']), len(code) - 1):
        yield dict(zip(code, (0, *tail)))


def greedy(case, edges):
    code = list(case['instructions'])
    layout = {code[0]: 0}
    free = set(range(1, case['slots']))
    while len(layout) < len(code):
        candidates = [(src, dst) for src, dst in edges
                      if src in layout and dst not in layout and edges[src, dst] > 0]
        if candidates:
            src, dst = min(candidates, key=lambda e: (-edges[e], code.index(e[0]), code.index(e[1])))
            ready = layout[src] + 1 + case['instructions'][src]
            slot = min(free, key=lambda x: (x - ready) % case['slots'])
        else:
            dst = next(k for k in code if k not in layout)
            slot = min(free)
        layout[dst] = slot
        free.remove(slot)
    return {k: layout[k] for k in code}


def optimize(case, profile):
    edges = weighted_edges(case, profile)
    best = None
    ties = []
    for layout in anchored_layouts(case):
        score = cost(case, layout, edges)
        if best is None or score < best:
            best, ties = score, [layout]
        elif score == best:
            ties.append(layout)
    return best, ties


def replay(case, layout, trace, phase, capture=True):
    """Independent tick oracle. Stops at the boundary before the closing entry fetch."""
    slots = case['slots']
    clock, head, waits = 0, phase, 0
    rows = []
    edge_waits = []

    def advance(kind, target):
        nonlocal clock, head
        if capture:
            rows.append((clock, head, kind, target))
        clock += 1
        head = 0 if head + 1 == slots else head + 1

    while head != layout[trace[0]]:
        advance('startup', trace[0])
    startup = clock
    for src, dst in zip(trace, trace[1:]):
        assert head == layout[src]
        advance('read', src)
        for _ in range(case['instructions'][src]):
            advance('execute', src)
        before_wait = clock
        while head != layout[dst]:
            advance('wait', dst)
            waits += 1
        edge_waits.append(clock - before_wait)
    if capture:
        rows.append((clock, head, 'boundary', trace[-1]))
    return {'startup': startup, 'wait': waits, 'ticks': clock, 'rows': rows, 'edge_waits':edge_waits}


def summarize(case, layout, profile, floor):
    edges = weighted_edges(case, profile)
    waiting = cost(case, layout, edges)
    active = sum(n * (1 + case['instructions'][src]) for (src, _), n in edges.items())
    ticks = active + waiting
    cycles = sum(case['profiles'][profile].values())
    return {'wait': waiting, 'edges':sum(edges.values()), 'active':active, 'ticks':ticks,
            'cycles':cycles, 'wait_per_edge':waiting / sum(edges.values()),
            'turns_per_cycle': ticks / (case['slots'] * cycles), 'gap': waiting - floor}


def path_patterns(case):
    """Group equivalent cost vectors, keeping counts and the first anchored layout."""
    paths = [path_edges(trace) for trace in case['paths'].values()]
    patterns = {}
    for layout in anchored_layouts(case):
        vector = tuple(cost(case, layout, path) for path in paths)
        if vector not in patterns:
            patterns[vector] = [0, layout]
        patterns[vector][0] += 1
    return patterns


def minimax(patterns, path_names):
    floors = tuple(map(min, zip(*patterns)))
    def regrets(vector):
        return tuple(value - floor for value, floor in zip(vector, floors))
    best = min(max(regrets(v)) for v in patterns)
    winners = [v for v in patterns if max(regrets(v)) == best]
    total = min(sum(regrets(v)) for v in winners)
    finalists = [v for v in winners if sum(regrets(v)) == total]
    picked = min(finalists, key=lambda v: tuple(patterns[v][1].values()))
    return {
        'paths': list(path_names),
        'pure_floors': list(floors), 'worst_regret': best,
        'primary_ties': sum(patterns[v][0] for v in winners),
        'secondary_ties': sum(patterns[v][0] for v in finalists),
        'selected_waits': list(picked), 'selected_regrets': list(regrets(picked)),
        'primary_patterns': [{'waits':list(v),'count':patterns[v][0]} for v in sorted(winners)],
        'layout': patterns[picked][1]
    }


def mix_scan(patterns, denominator=10):
    """Two-path experiments. Refit each count mix, reporting every training tie."""
    scan = []
    for first in range(denominator+1):
        score = {v: first*v[0]+(denominator-first)*v[1] for v in patterns}
        floor = min(score.values())
        winners = [v for v in patterns if score[v]==floor]
        picked = min(winners, key=lambda v:tuple(patterns[v][1].values()))
        scan.append({'counts':[first,denominator-first], 'floor':floor,
                     'ties':sum(patterns[v][0] for v in winners),
                     'layout':patterns[picked][1], 'waits':list(picked)})
    return scan


def analyze(case, training):
    require(training in case['profiles'], f"未知训练配置 {training}")
    floors, solutions = {}, []
    for name in case['profiles']:
        floor, optimal = optimize(case, name)
        floors[name] = floor
        if name == training:
            solutions = optimal
    layouts = {'source': dict(zip(case['instructions'], range(case['slots']))),
               'greedy':greedy(case, weighted_edges(case, training)), 'exact':solutions[0]}
    patterns = path_patterns(case)
    robust = minimax(patterns, case['paths'])
    layouts['robust'] = robust['layout']
    pure = [path_edges(trace) for trace in case['paths'].values()]
    strategy_waits = {name:[cost(case, lay, edge) for edge in pure] for name, lay in layouts.items()}
    tie_ranges = {}
    for name in case['profiles']:
        edges = weighted_edges(case, name)
        scores = [cost(case, layout, edges) for layout in solutions]
        tie_ranges[name] = [min(scores), max(scores)]
    return {'training': training, 'placements':math.perm(case['slots']-1, len(case['instructions'])-1),
            'ties':len(solutions), 'tie_ranges':tie_ranges, 'floors':floors,
            'minimax':robust, 'path_waits':strategy_waits,
            'mix_scan':mix_scan(patterns) if len(pure)==2 else [],
            'layouts':layouts, 'profiles':{name:{strategy:summarize(case, layout, name, floors[name])
            for strategy, layout in layouts.items()} for name in case['profiles']}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case')
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--train', help='选择计算布局的频数配置，默认取第一个')
    selection.add_argument('--mix', help='按 paths 顺序指定训练次数，例如 2,8')
    parser.add_argument('--strategy', choices=['source','greedy','exact','robust'], default='exact')
    parser.add_argument('--trace', help='要逐拍回放的路径，默认取第一条')
    parser.add_argument('--phase', type=int, default=0)
    parser.add_argument('--output', type=Path, help='导出 JSON 分析结果')
    parser.add_argument('--ticks', type=Path, help='导出逐拍 CSV')
    args = parser.parse_args()
    try:
        case = read_case(args.case)
        trace = args.trace or next(iter(case['paths']))
        require(trace in case['paths'], f"未知路径 {trace}")
        require(0 <= args.phase < case['slots'], "初相位超出槽位范围")
        training = args.train or next(iter(case['profiles']))
        if args.mix is not None:
            values = [int(n) for n in args.mix.split(',')]
            require(len(values)==len(case['paths']) and all(integer(n,0,1000000) for n in values)
                    and sum(values)>0, "mix 需按路径给出 0–1000000 次数，并至少运行一次")
            training = '@mix'
            case['profiles'][training] = dict(zip(case['paths'],values))
        result = analyze(case, training)
        run = replay(case, result['layouts'][args.strategy], case['paths'][trace], args.phase)
        if args.ticks:
            with args.ticks.open('w',encoding='utf-8',newline='') as file:
                writer = csv.writer(file)
                writer.writerow(('tick','head','state','symbol'))
                writer.writerows(run['rows'])
        result['replay'] = dict(path=trace, strategy=args.strategy, phase=args.phase,
                                **{k:v for k,v in run.items() if k != 'rows'})
        data = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
        if args.output:
            args.output.write_text(data, encoding='utf-8')
        else:
            print(data, end='')
    except (OSError, ValueError) as exc:
        parser.exit(2, f"输入或输出错误：{exc}\n")


if __name__ == '__main__':
    main()
