"""独立核证。用边连通闭包、Conway 父数和交替胜负树，不调用求解器。"""
import argparse
import json
from fractions import Fraction
from pathlib import Path

def require(condition, message):
    if not condition:
        raise ValueError(message)

def equal(actual, expected, message):
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), message)

def grounded(rows, roots, mask):
    candidates = [(i, r['u'], r['v']) for i, r in enumerate(rows) if mask & (1 << i)]
    seen = set(roots)
    while True:
        new = seen.union(*({u,v} for _,u,v in candidates if u in seen or v in seen))
        if new == seen:
            return sum(1 << i for i,u,_ in candidates if u in seen)
        seen = new

def check_simplicity(v, lo, hi):
    def inside(x):
        return (lo is None or lo < x) and (hi is None or x < hi)
    require(inside(v), f'{v} 超出严格开区间')
    q = v.denominator
    require(not q & (q-1), '分母非二的幂')
    if q > 1:
        parents = [v - Fraction(1,q), v + Fraction(1,q)]
    elif v:
        parents = [v - (1 if v > 0 else -1)]
    else:
        parents = []
    require(not any(inside(p) for p in parents), f'{v} 的父数仍在区间内')

def verify(cert):
    require(isinstance(cert, dict) and cert['format']=='ground-cut/1', '证书格式错误')
    g = cert['graph']
    rows, roots = g['edges'], g['ground']
    require(isinstance(roots,list) and roots and all(isinstance(x,str) and x for x in roots), '地面错误')
    require(isinstance(rows,list) and len(rows)<=18, '边数越界')
    require(all(isinstance(r,dict) and all(isinstance(r.get(k),str) and r[k] for k in ('id','u','v','color'))
                and r['color'] in ('B','R') for r in rows), '非法边')
    ids = [r['id'] for r in rows]
    require(len(set(ids))==len(ids), '边 ID 重复')
    names = lambda mask: [k for i,k in enumerate(ids) if (mask >> i) & 1]
    full = (1 << len(rows))-1
    claims = cert['states']
    require(isinstance(claims, list) and len(claims) <= full + 1, '状态表格式或长度不合法')
    require(all(isinstance(s, dict) and type(s.get('mask')) is int and 0 <= s['mask'] <= full
                for s in claims), '每个局面掩码须为范围内的 JSON 整数')
    start = grounded(rows, roots, full)
    frontier = [start]
    transitions = {}
    while frontier:
        m = frontier.pop()
        if m in transitions:
            continue
        transitions[m] = {i:grounded(rows,roots,m^(1<<i)) for i in range(len(rows)) if m & (1<<i)}
        frontier.extend(transitions[m].values())
    states = {s['mask']:s for s in cert['states']}
    require(len(states)==len(cert['states']) and states.keys()==transitions.keys(), 'DAG 缺失或多出局面')
    wins = {}
    for m in sorted(states):
        s = states[m]
        options = []
        for i,child in transitions[m].items():
            options.append(dict(cut=ids[i], color=rows[i]['color'], fallen=names(m & ~(child | (1<<i))),
                                next=child, value=states[child]['value']))
        bounds, winner = {}, {}
        for side, other, choose in [('B','R',max),('R','B',min)]:
            side_opts = [r for r in options if r['color']==side]
            bound = choose((Fraction(r['value']) for r in side_opts), default=None)
            bounds[side] = str(bound) if bound is not None else None
            for opt in side_opts:
                opt['optimal'] = Fraction(opt['value']) == bound
            wins[m,side] = any(not wins[r['next'],other] for r in side_opts)
            winner[side+'_first'] = side if wins[m,side] else other
        v = Fraction(s['value'])
        check_simplicity(v, *(Fraction(b) if b is not None else None for b in bounds.values()))
        require(wins[m,'B']==(v>0) and wins[m,'R']==(v<0), '胜负与局值符号冲突')
        equal(s, dict(mask=m,live=names(m),value=str(v),bounds=bounds,winner=winner,moves=options),
              f'局面 {m} 的边、最优余值或胜者不符')
    player, m, history = cert['first'], start, []
    require(player in ('B','R') and isinstance(cert['play'],list), '剪法格式错误')
    for eid in cert['play']:
        row = next((r for r in states[m]['moves'] if r['cut']==eid and r['color']==player), None)
        require(row is not None,'回放包含非法剪法')
        history.append(dict(before=m,**row))
        m = row['next']
        player = 'R' if player=='B' else 'B'
    budget = cert['report']['budget']
    require(type(budget) is int and len(states)<=budget<=2**18, '限额与访问数不符')
    equal(cert['report'],dict(initial=start,initially_fallen=names(full^start),initial_value=states[start]['value'],
                              history=history,turn=player,position=states[m],visited=len(states),budget=budget),
          '摘要或回放不符')
    return len(states)

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description='独立重建落边、局值、双方胜负与回放')
    cli.add_argument('certificate',type=Path)
    args = cli.parse_args()
    try:
        print(f'核验通过：{verify(json.loads(args.certificate.read_text(encoding="utf-8")))} 个局面')
    except (OSError, ValueError, TypeError, KeyError, ZeroDivisionError, IndexError) as err:
        cli.exit(2, f'证书无效：{err}\n')
