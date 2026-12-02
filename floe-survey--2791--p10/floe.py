#!/usr/bin/env python3
"""冰湖测线 • chart format FL1. All gameplay depends only on Python's standard library."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
import sys

STATIONS = "ABCDEFGHIJKL"
CAMP = "E"
GRID = tuple(sorted(
    [a+b for a,b in zip(STATIONS, STATIONS[1:]) if a not in "DHL"]
    + [a+b for a,b in zip(STATIONS, STATIONS[4:])]))
STATUS = {"field":"在湖面", "landed":"回营成功", "short":"回营样本不足",
          "empty":"口粮耗尽", "stranded":"冰线已断"}


def neighbours(edges, station):
    return tuple(e.replace(station, "") for e in edges if station in e)


def circuits(path=CAMP):
    for dest in neighbours(GRID, path[-1]):
        if dest == CAMP and len(path) == 8:
            yield path + CAMP
        elif dest not in path and len(path) < 8:
            yield from circuits(path+dest)


CIRCUITS = tuple(circuits())


@dataclass(frozen=True)
class Lake:
    seed: int
    edges: tuple
    samples: dict
    caches: frozenset
    food: int
    certificate: str


def edge(a, b):
    return "".join(sorted((a,b)))


def generate(seed):
    if type(seed) != int or not 0 <= seed <= 4294967295:
        raise ValueError("种子须为 0 至 4294967295 的整数")
    def order(items, purpose):
        return sorted(items, key=lambda x: sha256(f'FL1/{seed}/{purpose}/{x}'.encode()).digest())
    circuit = order(CIRCUITS, "circuit")[0]
    links = {edge(a,b) for a,b in zip(circuit,circuit[1:])}
    connected = set(circuit)
    candidates = order(GRID, "links")
    while len(connected) < len(STATIONS):
        bridge = next(e for e in candidates if len(connected.intersection(e)) == 1)
        links.add(bridge)
        connected.update(bridge)
    # 14–16 of the grid's 17 lines remain. Leaves may be enticing dead ends.
    links.update([e for e in candidates if e not in links][:2+seed%3])
    cache = order(circuit[1:5], "near depot")[0]
    outer = set(STATIONS)-set(circuit)
    caches = frozenset([cache, order(outer, "far depot")[0]])
    core = order(set(circuit)-caches-{CAMP}, "core")[:2]
    other = order(set(STATIONS)-caches-{CAMP}-set(core), "other")[:3]
    points = order("34578", "samples")
    return Lake(seed, tuple(sorted(links)), dict(zip(core+other,map(int,points))),
                caches,6,circuit)


@dataclass(frozen=True)
class State:
    route: str
    food: int
    used: frozenset
    bag: frozenset
    status: str
    score: int


def start(lake):
    return State(CAMP, lake.food, frozenset(), frozenset(), "field", 0)


def moves(lake, state):
    if state.status != "field":
        return ()
    return neighbours([e for e in lake.edges if e not in state.used],state.route[-1])


def step(lake, state, dest):
    if state.status != "field":
        raise ValueError("此局已结算")
    last = state.route[-1]
    link = edge(last,dest)
    if len(dest)!=1 or dest not in STATIONS or link not in lake.edges:
        raise ValueError(f"{last} 到 {dest} 没有冰线")
    if link in state.used:
        raise ValueError(f"{link} 已断，双向均无法通过")
    route = state.route+dest
    used = state.used | {link}
    food = state.food-1 + (2 if dest in lake.caches and dest not in state.route else 0)
    bag = state.bag | ({dest} if dest in lake.samples else set())
    status = "field"
    if dest == CAMP:
        status = "landed" if len(bag)>=2 else "short"
    elif food == 0:
        status = "empty"
    elif not any(dest in e and e not in used for e in lake.edges):
        status = "stranded"
    score = sum(lake.samples[s] for s in bag)+food if status == "landed" else 0
    return State(route, food, used, bag, status, score)


def replay(lake, route):
    if not route or route[0] != CAMP:
        raise ValueError("路线必须以营地 E 开头")
    states = [start(lake)]
    for idx,dest in enumerate(route[1:],1):
        try:
            states.append(step(lake,states[-1],dest))
        except ValueError as err:
            raise ValueError(f"第 {idx} 步：{err}") from err
    return states


def endings(lake, state=None):
    def visit(state):
        if state.status != "field":
            yield state
        else:
            for dest in moves(lake,state):
                yield from visit(step(lake,state,dest))
    yield from visit(start(lake) if state is None else state)


def solve(lake):
    return max((s for s in endings(lake) if s.status == "landed"), key=lambda s:s.score)


def alternatives(lake, state):
    """For each legal next step, certify the best banked return and a witness."""
    options = []
    for dest in moves(lake, state):
        after = step(lake, state, dest)
        returns = (end for end in endings(lake, after) if end.status == "landed")
        best = max(returns, key=lambda end: end.score, default=None)
        options.append(dict(destination=dest, food=after.food,
                            best_score=best.score if best else None,
                            witness=best.route if best else None))
    return options


def draw(lake, state):
    for r in range(3):
        row, down = [], []
        for c in range(4):
            i = 4*r+c
            pos = STATIONS[i]
            row.append(f'[{pos}]' if pos==state.route[-1] else f' {pos} ')
            if c<3:
                e = edge(pos,STATIONS[i+1])
                row.append(' x ' if e in state.used else '---' if e in lake.edges else '   ')
            if r<2:
                e = edge(pos,STATIONS[i+4])
                down.append(' x ' if e in state.used else ' | ' if e in lake.edges else '   ')
        print(''.join(row))
        if down:
            print('   '.join(down))
    print("样本", " ".join(f"{k}={v}" for k,v in sorted(lake.samples.items())),
          " | 首访 +2", " ".join(sorted(lake.caches)), " | 营地 E")


def report(state):
    bag = ''.join(sorted(state.bag)) or '—'
    print(f"{state.route:<12} 口粮 {state.food:2}  样本 {bag:<5}  {STATUS[state.status]}  已入库 {state.score} 分")


def cli(argv=None):
    parser = argparse.ArgumentParser(description="冰湖测线 FL1 · 可打印单人策略游戏")
    modes = parser.add_subparsers(dest="mode",required=True)
    for mode, helptext in [('play','互动走棋或续走'),('replay','逐步核算纸上记录'),('solve','显示基础证书与最优路线'),('debrief','比较当前岔口各条路的可回营最高分')]:
        sub = modes.add_parser(mode,help=helptext)
        sub.add_argument('seed', type=int,help='0..4294967295')
        if mode == 'play':
            sub.add_argument('route',nargs='?', default=CAMP)
        if mode in ('replay', 'debrief'):
            sub.add_argument('route')
    args=parser.parse_args(argv)
    try:
        lake=generate(args.seed)
        if args.mode == 'solve':
            print("基础证书"); report(replay(lake,lake.certificate)[-1])
            print("穷举最高"); report(solve(lake))
            return
        states=replay(lake,args.route.upper())
        if args.mode=='debrief':
            choices = alternatives(lake, states[-1])
            if not choices:
                report(states[-1])
            for choice in choices:
                outcome = ('无法带足样本回营' if choice['witness'] is None else
                           f"最高 {choice['best_score']} 分，见证 {choice['witness']}")
                print(f"去 {choice['destination']}，走后余粮 {choice['food']}：{outcome}")
            return
        if args.mode=='replay':
            for s in states:
                report(s)
            return
        state=states[-1]
        print("至少取两个不同样本并回 E。每步扣 1 口粮，过线即断；回营得样值之和加余粮。")
        while True:
            draw(lake,state)
            report(state)
            if state.status != 'field':
                break
            try:
                dest=input(f"下一站 {'/'.join(moves(lake,state))}，或 Q 暂停 > ").strip().upper()
            except EOFError:
                dest='Q'
            if dest=='Q':
                print(f"续走：python floe.py play {lake.seed} {state.route}")
                break
            try:
                state=step(lake,state,dest)
            except ValueError as err:
                print(err)
    except ValueError as err:
        parser.error(str(err))


if __name__=='__main__':
    cli()
