"""Shared six-seat rules. Seats are fixed clockwise, wells are attached to the wheel."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

DISHES = {'藕':'桂花糯米藕', '鱼':'葱油小黄鱼', '笋':'油焖春笋', '芋':'葱香芋艿', '菇':'双菇面筋', '豆':'毛豆炒雪菜'}
NAMES = ('外婆','阿岑','小禾','舅舅','阿满','阿桥')
WELLS = 'ABCDEF'
DIRECTIONS = (0, 1, -1, 2, -2)


def bounded(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'{label} 应为 {low} 至 {high} 的整数')
    return value


def pairs(value, n, label):
    if not isinstance(value, list) or len(value) != n:
        raise ValueError(f'{label} 应有 {n} 项')
    return value


def plate(value):
    dish, portions = pairs(value, 2, '菜碟')
    if not isinstance(dish, str) or dish not in DISHES:
        raise ValueError('菜名需使用 藕、鱼、笋、芋、菇、豆')
    return (dish, bounded(portions, 1, 3, '份数'))


@dataclass(frozen=True)
class Recipe:
    title: str
    intro: str
    wishes: tuple
    initial: tuple
    lights: tuple
    offers: tuple
    digest: str


def read_recipe(path):
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(raw, dict) or not all(k in raw for k in ('title','intro','wishes','initial','lights','offers')):
        raise ValueError('菜单字段不全')
    if not all(isinstance(raw[k], str) and raw[k].strip() for k in ('title','intro')):
        raise ValueError('菜单名称与介绍须为非空文字')
    wishes = tuple(pairs(raw['wishes'], 6, '心愿'))
    if any(not isinstance(x, str) or x not in DISHES for x in wishes):
        raise ValueError('六席心愿须使用菜名简称')
    initial = tuple(None if x is None else plate(x) for x in pairs(raw['initial'], 6, '初盘'))
    lights = []
    for line in pairs(raw['lights'], 9, '亮席'):
        a, b = pairs(line, 2, '每回亮席')
        a = bounded(a, 1, 6, '席号') - 1
        b = bounded(b, 1, 6, '席号') - 1
        if a == b:
            raise ValueError('同回合亮席须不同')
        lights.append((a,b))
    offers = tuple(tuple(plate(x) for x in pairs(row, 3, '候选菜')) for row in pairs(raw['offers'], 9, '菜序'))
    canonical = json.dumps(raw, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    return Recipe(raw['title'],raw['intro'],wishes,initial,tuple(lights),offers,hashlib.sha256(canonical).hexdigest())


@dataclass(frozen=True)
class State:
    turn: int
    heading: int
    platter: tuple
    counts: tuple
    wishes_met: int


def start(recipe):
    return State(0,0,recipe.initial,(0,)*6,0)


def last_lights(recipe):
    """Last one-based turn for each seat, or None for a custom menu with no light."""
    turns = [None] * len(NAMES)
    for turn, pair in enumerate(recipe.lights, 1):
        for seat in pair:
            turns[seat] = turn
    return tuple(turns)


def load_choices(state):
    return (1,2,3) if None in state.platter else (0,)


def step(recipe, state, choice, rotation):
    if state.turn >= 9:
        raise ValueError('九回合已经结束')
    if type(choice) is not int or choice not in load_choices(state):
        raise ValueError('存在空格时选 1 至 3 号菜，满盘只能选 0')
    if type(rotation) is not int or rotation not in DIRECTIONS:
        raise ValueError('转法须为 -2、-1、0、1 或 2')
    platter = list(state.platter)
    loaded = None
    if choice:
        well = platter.index(None)
        dish, count = recipe.offers[state.turn][choice-1]
        platter[well] = (dish,count)
        loaded = (WELLS[well],dish,count)
    heading = (state.heading + rotation) % 6
    counts = list(state.counts)
    wishes = state.wishes_met
    bites = []
    for seat in recipe.lights[state.turn]:
        well = (seat - heading) % 6
        portion = platter[well]
        dish = None
        if portion is not None:
            dish, count = portion
            platter[well] = (dish, count-1) if count > 1 else None
            counts[seat] += 1
            if dish == recipe.wishes[seat]:
                wishes |= 1 << seat
        bites.append((seat+1,WELLS[well],dish))
    after = State(state.turn+1,heading,tuple(platter),tuple(counts),wishes)
    return after, {'turn':after.turn, 'choice':choice, 'rotation':rotation,'loaded':loaded,
                   'a_at_seat':heading+1,'bites':bites,'remaining':after.platter}


def won(state):
    return state.turn == 9 and min(state.counts) >= 2 and state.wishes_met == 63


def replay(recipe, moves):
    if not isinstance(moves, (list,tuple)) or len(moves) > 9:
        raise ValueError('局谱最多九步')
    state = start(recipe)
    events = []
    for move in moves:
        if not isinstance(move,(tuple,list)) or len(move) != 2:
            raise ValueError('每步应是 [菜号, 转格]')
        state, event = step(recipe,state,*move)
        events.append(event)
    return state, events


def meals(events):
    bowls = [[] for _ in NAMES]
    for event in events:
        for seat, _, dish in event['bites']:
            bowls[seat-1].append(dish or '空')
    return [''.join(bowl) for bowl in bowls]


class SearchLimit(RuntimeError):
    pass


def solve(recipe, state=None, max_nodes=120000):
    """DFS with failed-state memo and safe per-seat future-opportunity bounds."""
    state = state or start(recipe)
    missed = set()
    visits = 0
    future = [tuple(sum(seat in pair for pair in recipe.lights[t:]) for seat in range(6)) for t in range(10)]

    def search(s):
        nonlocal visits
        visits += 1
        if visits > max_nodes:
            raise SearchLimit(f'已检查 {max_nodes} 个节点，尚未得出结论')
        if s.turn == 9:
            return [] if won(s) else None
        if s in missed:
            return None
        for i, later in enumerate(future[s.turn]):
            if s.counts[i] + later < 2 or (later == 0 and not s.wishes_met & (1 << i)):
                return None
        available = {p[0] for p in s.platter if p}
        for offers in recipe.offers[s.turn:]:
            available.update(dish for dish, _ in offers)
        if any(not s.wishes_met & (1 << i) and wish not in available for i,wish in enumerate(recipe.wishes)):
            return None
        ranked = []
        for choice in load_choices(s):
            for rotation in DIRECTIONS:
                after, _ = step(recipe,s,choice,rotation)
                wish_urgency = sum((5-future[after.turn][i]) for i in range(6) if after.wishes_met & (1 << i))
                score = (wish_urgency, sum(min(n,2) for n in after.counts), sum(after.counts))
                ranked.append((score,(choice,rotation),after))
        ranked.sort(key=lambda entry:entry[0], reverse=True)
        for _, move, after in ranked:
            suffix = search(after)
            if suffix is not None:
                return [move] + suffix
        missed.add(s)
        return None

    answer = search(state)
    return answer, {'visited': visits, 'memoized_failures': len(missed)}
