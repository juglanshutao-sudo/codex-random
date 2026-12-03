"""Violin chord allocation on four physical strings in IV → I order."""
from dataclasses import dataclass
from itertools import permutations
import re

NAMES = 'C C# D D# E F F# G G# A A# B'.split()
BASE = dict(zip('CDEFGAB', (0, 2, 4, 5, 7, 9, 11)))
FINGERS = ((-1, 0), (1, 2), (3, 4), (5, 6))
ROMAN = ('IV', 'III', 'II', 'I')


def pitch(token):
    if not isinstance(token, str):
        raise ValueError('音名必须是字符串')
    m = re.fullmatch(r'([A-G])([#b♯♭]?)([0-8])', token)
    if not m:
        raise ValueError(f'无法识别音名 {token!r}，例 F#4、Bb3')
    letter, accidental, octave = m.groups()
    return 12*(1+int(octave)) + BASE[letter] + int(accidental in ('#','♯')) - int(accidental in ('b','♭'))


def spell(n):
    return NAMES[n % 12]+str(n//12-1)


def integer(value, lo, hi, label):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f'{label} 须为 {lo} 至 {hi} 的整数')
    return value


def tuning(item):
    if not isinstance(item, list) or len(item) != 4:
        raise ValueError('从 IV 到 I 填写四个空弦音')
    return tuple(pitch(t) for t in item)


def load_score(raw):
    if not isinstance(raw, dict):
        raise ValueError('作品须为 JSON 对象')
    title = raw.get('title')
    if not isinstance(title, str) or not title.strip():
        raise ValueError('请填写标题')
    standard = tuning(raw.get('standard'))
    tempo = integer(raw.get('tempo'), 35, 240, '速度')
    stop = integer(raw.get('max_stop', 16), 1, 24, '最高按音')
    span = integer(raw.get('max_span', 5), 0, 6, '指距')
    setups = raw.get('tunings')
    if not isinstance(setups, list) or not 2 <= len(setups) <= 6:
        raise ValueError('请选择 2 至 6 个调弦方案')
    parsed = []
    for s in setups:
        if not isinstance(s, dict) or not isinstance(s.get('name'),str) or not s['name'].strip():
            raise ValueError('定弦须有名称')
        parsed.append((s['name'], tuning(s.get('strings'))))
    items = raw.get('events')
    if not isinstance(items,list) or not 1 <= len(items) <= 256:
        raise ValueError('乐句须有 1 至 256 个事件')
    events = []
    for i, e in enumerate(items, 1):
        if not isinstance(e, dict) or not isinstance(e.get('notes'), list) or len(e['notes'])>4:
            raise ValueError(f'事件 {i} 须含 0 至 4 个音')
        beats = e.get('beats')
        if type(beats) not in (int,float) or beats not in (.25,.5,.75,1,1.5,2,3,4):
            raise ValueError(f'事件 {i} 的时值须为 ¼、½、¾、1、1½、2、3 或 4 拍')
        try:
            notes = tuple(pitch(n) for n in e['notes'])
        except ValueError as err:
            raise ValueError(f'事件 {i}：{err}') from err
        locks=e.get('strings')
        if locks is not None:
            if not isinstance(locks,list) or len(locks)!=len(notes):
                raise ValueError(f'事件 {i} 的指定弦须与音符逐一对应')
            for lock in locks:
                if lock is not None:
                    integer(lock,1,4,f'事件 {i} 的弦号')
        events.append((notes, beats))
    return title, tempo, standard, parsed, events, stop, span


@dataclass(frozen=True)
class Shape:
    strings: tuple
    stops: tuple
    fingers: tuple
    anchor: int
    effort: int


def shapes(notes, opens, limit, span, locks=None):
    locks=locks or [None]*len(notes)
    if not notes:
        return [Shape((), (), (), a, 0) for a in range(1,limit+1)], None
    reachable = [tuple(i for i,o in enumerate(opens) if 0 <= p-o <= limit) for p in notes]
    if any(not r for r in reachable):
        names = [spell(p) for p,r in zip(notes,reachable) if not r]
        return [], f'超出空弦至 +{limit} 半音的范围：'+'、'.join(names)
    forced = [k for k in locks if k is not None]
    if len(set(forced))!=len(forced):
        return [], '同一根弦被指定给多个同时发声的音'
    for i,number in enumerate(locks):
        if number is not None:
            s=4-number
            if s not in reachable[i]:
                return [], f'{spell(notes[i])} 无法在指定的 {ROMAN[s]} 弦上按出'
            reachable[i]=(s,)
    flags = [False]*3
    results = []
    for strings in permutations(range(4), len(notes)):
        if any(s not in r for s, r in zip(strings,reachable)):
            continue
        # Canonical order for duplicate pitches, without collapsing their voices.
        if any(notes[i] == notes[j] and locks[i]==locks[j] and strings[i]>strings[j] for i in range(len(notes)) for j in range(i+1,len(notes))):
            continue
        flags[0] = True
        if max(strings)-min(strings)+1 != len(strings):
            continue
        flags[1] = True
        offsets = tuple(n-opens[s] for n,s in zip(notes, strings))
        pressed = [x for x in offsets if x]
        width = max(pressed)-min(pressed) if pressed else 0
        if width > span:
            continue
        flags[2] = True
        for anchor in range(1,limit+1):
            fingers = tuple(0 if not k else next((j for j,ds in enumerate(FINGERS, 1) if k-anchor in ds), -1) for k in offsets)
            if -1 in fingers:
                continue
            # A stopped finger may bar contiguous courses only, at one offset.
            barre_ok = True
            for finger in set(fingers)-{0}:
                used = [i for i,f in enumerate(fingers) if f==finger]
                ss = [strings[i] for i in used]
                if len({offsets[i] for i in used})!=1 or max(ss)-min(ss)+1!=len(ss):
                    barre_ok=False
                    break
            if barre_ok:
                effort = len(pressed)*2 + width + (abs(anchor-2) if pressed else 0)
                results.append(Shape(strings,offsets,fingers,anchor,effort))
    why = next((text for ok,text in zip(flags, ('多个实音争用同一根弦', '可用弦不相邻，弓无法连续覆盖', f'按音间距超过 {span} 半音')) if not ok),
               '同一手框中手指无法分配（含同指横按限制）')
    return results, None if results else why


def adjustments(notes, opens, limit, span, locks):
    # Every proposed edit is independently fed through the same feasibility
    # test, at this chord only. Never present a remedy inferred from a label.
    hints=[]
    if locks and any(n is not None for n in locks) and shapes(notes,opens,limit,span)[0]:
        hints.append('解除此事件指定弦')
    for new_span in range(span+1,7):
        if shapes(notes,opens,limit,new_span,locks)[0]:
            hints.append(f'把指距放宽到 {new_span} 半音')
            break
    for new_limit in range(limit+1,25):
        if shapes(notes,opens,new_limit,span,locks)[0]:
            hints.append(f'把最高按音提高到 +{new_limit} 半音')
            break
    if not hints:
        for amount in (1,2,3):
            for index,op in enumerate(opens):
                for change in (-amount, amount):
                    alternative=list(opens)
                    alternative[index]+=change
                    if shapes(notes,alternative,limit,span,locks)[0]:
                        return [f'将 {ROMAN[index]} 弦空弦由 {spell(op)} 改为 {spell(op+change)}']
    return hints


def solve(events, opens, standard, limit, span, pins=None):
    layers, errors = [], []
    for i,(notes,_) in enumerate(events,1):
        locks=pins[i-1] if pins else None
        states, why = shapes(notes,opens,limit,span,locks)
        layers.append(states)
        if why:
            errors.append({'event':i,'reason':why,'adjustments':adjustments(notes,opens,limit,span,locks)})
    if errors:
        return {'possible':False,'errors':errors}
    # Edges depend only on anchor, so all earlier shapes at the same anchor
    # can share one best predecessor, without modifying the exact optimum.
    previous = {}
    parents = []
    for i, layer in enumerate(layers):
        current, links = {}, {}
        for s in layer:
            if i:
                cost, prior = min((cost + 3*abs(anchor-s.anchor), anchor) for anchor,(cost,_) in previous.items())
            else:
                cost, prior = 3*abs(2-s.anchor), None
            total = cost+s.effort
            if s.anchor not in current or total < current[s.anchor][0]:
                current[s.anchor] = (total,s)
                links[s.anchor] = prior
        parents.append((current,links))
        previous = current
    anchor = min(previous, key=lambda k:(previous[k][0],k))
    cost = previous[anchor][0]
    route = []
    for states,links in reversed(parents):
        route.append(states[anchor][1])
        anchor = links[anchor]
    route.reverse()
    path = []
    prev = 2
    for i,(s,(notes,beats)) in enumerate(zip(route,events),1):
        rows = [{'sound':n,'written':standard[k]+off,'string':4-k,'stop':off,'finger':f}
                for n,k,off,f in zip(notes,s.strings,s.stops,s.fingers)]
        path.append({'event':i,'beats':beats,'anchor':s.anchor,'shift':s.anchor-prev,
                     'effort':s.effort,'choices':len(layers[i-1]),'notes':rows})
        prev = s.anchor
    return {'possible':True,'cost':cost,'shift_distance':sum(abs(p['shift']) for p in path),
            'open_count':sum(n['finger']==0 for p in path for n in p['notes']), 'path':path}


def arrange(raw):
    title, tempo, standard, presets, events, stop, span = load_score(raw)
    pins=[e.get('strings') for e in raw['events']]
    solutions=[{'name':name,'strings':opens,**solve(events,opens,standard,stop,span,pins)} for name,opens in presets]
    for t in solutions:
        if not t['possible']:
            t['playable_alternatives']=[u['name'] for u in solutions if u['possible']]
    return {'title':title,'tempo':tempo,'standard':standard,'max_stop':stop,'max_span':span,
            'events':[{'sound':p,'beats':b,'pins':locks} for (p,b),locks in zip(events,pins)],
            'tunings':solutions}
