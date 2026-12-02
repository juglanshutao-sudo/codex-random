"""Dead Air Duet. Offline adjudication for the enclosed two-player paper game."""
import argparse
from collections import deque
from dataclasses import dataclass
from itertools import combinations, permutations
import json
import re
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parent
DEFAULT = BASE / 'cases' / 'last-ferry.json'
LETTERS = 'ABCDE'
QUESTIONS = tuple(''.join(p) for p in combinations(LETTERS, 2))
WORLDS = tuple(''.join(p) for p in permutations(LETTERS))
REPLIES = ('+', '-', '?')


def read_json(path):
    with Path(path).open(encoding='utf-8') as stream:
        return json.load(stream)


def holds(word, rule):
    kind, x, y, *rest = rule
    gap = word.index(y) - word.index(x)
    if kind == 'before':
        return gap > 0
    if kind == 'next':
        return gap == 1
    if kind == 'distance':
        return abs(gap) == rest[0]
    raise ValueError(f'未知线索类型 {kind}')


def initial(case):
    return tuple(tuple(w for w in WORLDS if all(holds(w, c['rule']) for c in role['clues']))
                 for role in case['roles'])


def check_role(role):
    if not isinstance(role, dict) or not all(isinstance(role.get(k), str) and role[k].strip()
                                             for k in ('name', 'place', 'memo')):
        raise ValueError('角色名称、地点、手记需要非空文字')
    focus = role.get('focus', list(QUESTIONS))
    if (not isinstance(focus,list) or not focus or any(q not in QUESTIONS for q in focus)
            or len(set(focus)) != len(focus)):
        raise ValueError('参考频点须为互不重复的有效电码')
    if not isinstance(role.get('clues'), list) or not role['clues']:
        raise ValueError('角色必须有线索')
    for clue in role['clues']:
        r = clue.get('rule') if isinstance(clue, dict) else None
        if not isinstance(r, list) or len(r) not in (3, 4) or not isinstance(clue.get('text'), str):
            raise ValueError('线索需要文字和规则')
        kind, x, y, *rest = r
        if x not in list(LETTERS) or y not in list(LETTERS) or x == y:
            raise ValueError('线索代号有误')
        if not ((kind in ('before', 'next') and not rest) or
                (kind == 'distance' and len(rest) == 1 and type(rest[0]) is int and 1 <= rest[0] <= 4)):
            raise ValueError('不支持的线索关系或距离')


def load_case(path):
    case = read_json(path)
    if not isinstance(case, dict) or not all(isinstance(case.get(k), str) and case[k].strip()
        for k in ('id', 'number', 'title', 'station', 'intro', 'ending')):
        raise ValueError('缺少案卷文字')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', case['id']):
        raise ValueError('案号须为小写英文、数字或连字符')
    names = case.get('cylinders')
    if not isinstance(names, dict) or set(names) != set(LETTERS) or not all(isinstance(v,str) and v.strip() for v in names.values()):
        raise ValueError('需要 A 至 E 五只蜡筒的名称')
    if type(case.get('budget')) is not int or not 1 <= case['budget'] <= 12:
        raise ValueError('电量必须是 1 至 12 的整数')
    roles = case.get('roles')
    if not isinstance(roles, list) or len(roles) != 2:
        raise ValueError('需要两份角色档案')
    for role in roles:
        check_role(role)
    a, b = initial(case)
    if min(len(a), len(b)) < 2 or len(set(a) & set(b)) != 1:
        raise ValueError('案卷须各自多解、联合唯一')
    return case


def answer(orders, q):
    if q not in QUESTIONS:
        raise ValueError(f'电码应为 {", ".join(QUESTIONS)}')
    values = {holds(w, ('before', q[0], q[1])) for w in orders}
    if not values:
        raise ValueError('候选集为空')
    return '?' if len(values) == 2 else '+' if True in values else '-'


@dataclass(frozen=True)
class Turn:
    question: str
    reply: str
    counts: tuple


def transmit(ledgers, asker, q):
    reply = answer(ledgers[1 - asker], q)
    updated = list(ledgers)
    if reply != '?':
        updated[asker] = tuple(w for w in ledgers[asker] if holds(w, ('before', *q)) == (reply == '+'))
    return tuple(updated), Turn(q, reply, tuple(map(len, updated)))


def as_order(value):
    if not isinstance(value, str) or sorted(value) != list(LETTERS):
        raise ValueError('播出单须将 A 至 E 各填一次')
    return value


def replay(case, record):
    if not isinstance(record, dict) or record.get('case') != case['id'] or not isinstance(record.get('telegrams'), list):
        raise ValueError('记录须包含相符的 case 及 telegrams 数组')
    ledgers = initial(case)
    turns = []
    for i, row in enumerate(record['telegrams']):
        if i >= case['budget']:
            raise ValueError('超过本局电量')
        if tuple(map(len, ledgers)) == (1, 1):
            raise ValueError('两方均已唯一，记录应结束')
        if not isinstance(row, list) or len(row) != 2 or row[1] not in (*REPLIES, '−'):
            raise ValueError('每条记录须写 [电码, 回电]；回电限定 + - ?')
        ledgers, turn = transmit(ledgers, i % 2, row[0])
        if turn.reply != row[1].replace('−', '-'):
            raise ValueError(f'第 {i+1} 封回电应为 {turn.reply}')
        turns.append(turn)
    outcome = '进行中'
    if 'ballots' in record:
        if len(turns) < case['budget'] and any(len(ws) != 1 for ws in ledgers):
            raise ValueError('仍有电量且证据未齐，尚未到封单时间')
        ballots = record['ballots']
        if not isinstance(ballots, list) or len(ballots) != 2:
            raise ValueError('须同时提交两张播出单')
        words = [as_order(w) for w in ballots]
        solution, = set(initial(case)[0]) & set(initial(case)[1])
        outcome = '复播成功' if words == [solution, solution] and all(len(ws)==1 for ws in ledgers) else '封存'
    elif len(turns) == case['budget'] or all(len(ws)==1 for ws in ledgers):
        outcome = '等待交单'
    return turns, ledgers, outcome


def rescue(ledgers, asker, budget):
    """A shortest legal continuation, including any compulsory no-change turn."""
    queue = deque([(ledgers, asker, ())])
    seen = {(ledgers, asker)}
    while queue:
        current, who, path = queue.popleft()
        if all(len(ws) == 1 for ws in current):
            return path
        if len(path) >= budget:
            continue
        # For equivalent first moves, prefer a question still open to the asker.
        questions = sorted(QUESTIONS, key=lambda q: answer(current[who],q) != '?')
        for q in questions:
            after,turn = transmit(current,who,q)
            state = (after,1-who)
            if state not in seen:
                seen.add(state)
                queue.append((after,1-who,path+(turn,)))
    return None


def main():
    p = argparse.ArgumentParser(description='沉默电台 · 纸本记录复核台（结算后使用）')
    p.add_argument('--case', type=Path, default=DEFAULT, help='案卷 JSON')
    sub = p.add_subparsers(dest='action', required=True)
    sub.add_parser('audit', help='揭示唯一解并核对两套候选数')
    sub.add_parser('pack', help='定位纸本材料')
    log = sub.add_parser('replay', help='复核回电、轮次、电量与交单')
    log.add_argument('record', type=Path)
    cue = sub.add_parser('cue',help='选用中继台：根据公开电报簿只提示下一道电码')
    cue.add_argument('record',type=Path)
    args = p.parse_args()
    try:
        case = load_case(args.case)
        if args.action == 'audit':
            a, b = initial(case)
            print(json.dumps({'universe':len(WORLDS), 'role_counts':[len(a),len(b)],
                              'joint':sorted(set(a)&set(b))}, ensure_ascii=False))
        elif args.action == 'pack':
            folder = BASE/'print'/case['id']
            if not (folder/'00-rules.pdf').is_file():
                raise ValueError('该案卷尚无印件，请运行 make_print.py')
            print(folder/'00-rules.pdf')
        elif args.action == 'cue':
            record = read_json(args.record)
            turns, ledgers, outcome = replay(case,record)
            if outcome != '进行中':
                print('本局已到封单或结算时刻。')
            else:
                path = rescue(ledgers,len(turns)%2,case['budget']-len(turns))
                print(f'下封试问 {path[0].question}' if path else '剩余电量已不足以让双方都获得唯一解。')
        else:
            turns, _, outcome = replay(case, read_json(args.record))
            for i,t in enumerate(turns,1):
                print(f'{i:02} {t.question} {t.reply}   {t.counts[0]}/{t.counts[1]}')
            print(outcome)
    except (ValueError, OSError) as exc:
        p.exit(2, f'资料错误：{exc}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
