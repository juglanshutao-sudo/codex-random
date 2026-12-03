"""Single-event, individual swimming seed lists. All time arithmetic is integral."""
import hashlib
import json
import math
import re
from collections import defaultdict

RULES = ('WA-2025-06', 'WA-2026-11')
DISTANCES = (50, 100, 200, 400, 800, 1500)
LANES = (5, 6, 7, 8, 9, 10)


def centiseconds(raw):
    value = raw.strip().upper()
    if value in ('', 'NT'):
        return None
    match = re.fullmatch(r'(?:(\d{1,3}):([0-5]\d)|(\d{1,5}))(?:\.(\d{1,2}))?', value)
    if not match:
        raise ValueError(f'invalid time {raw!r}; expected ss.hh, m:ss.hh or NT')
    minutes, seconds, total, fraction = match.groups()
    cs = (int(total or 0) + int(minutes or 0)*60 + int(seconds or 0))*100 + int((fraction or '').ljust(2, '0'))
    if cs == 0:
        raise ValueError('zero is not a competitive time; enter NT for no time')
    return cs


def display(cs):
    if cs is None:
        return 'NT'
    seconds, hundredths = divmod(cs, 100)
    minutes, seconds = divmod(seconds, 60)
    return f'{minutes}:{seconds:02}.{hundredths:02}' if minutes else f'{seconds}.{hundredths:02}'


def lane_order(lanes):
    if lanes not in LANES:
        raise ValueError(f'unsupported number of lanes {lanes}')
    start = 0 if lanes == 10 else 1
    centre = start + (lanes - 1)//2
    return sorted(range(start, start+lanes), key=lambda lane: (abs(lane-centre), -lane))


def draw(entries, seed, official):
    groups = defaultdict(list)
    for athlete in entries:
        groups[athlete['cs']].append(athlete['id'])
    orders = {}
    for cs, ids in groups.items():
        if len(ids) < 2:
            continue
        label = display(cs)
        if label in official:
            members = official[label]
            if not isinstance(members, list) or sorted(members) != sorted(ids):
                raise ValueError(f'official draw for {label} must list its exact athlete IDs once')
            orders[label] = {'source':'official', 'ids': members}
        else:
            def lot_key(member):
                key = json.dumps([seed, label, member], ensure_ascii=False, separators=(',',':'))
                return hashlib.sha256(key.encode()).digest(), member
            orders[label] = {'source':'seed', 'ids':sorted(ids, key=lot_key)}
    if official.keys() - orders.keys():
        raise ValueError('official order supplied for an unknown or untied time')
    return orders


def ranked(entries, orders):
    tie_index = {member: i for order in orders.values() for i, member in enumerate(order['ids'])}
    return sorted(entries, key=lambda a: (a['cs'] is None, a['cs'] or 0, tie_index.get(a['id'], 0)))


def assign(entries, lanes, distance, orders):
    order = lane_order(lanes)
    count = len(entries)
    if count == 0:
        raise ValueError('no active entries to seed')
    heats = math.ceil(count / lanes)
    circles = min(heats, 2 if distance in (400, 800, 1500) else 3)
    tail = list(range(heats, heats-circles, -1)) * lanes
    if heats == circles:
        heat_sequence = tail[:count]
    else:
        first_size = max(3, count-(heats-1)*lanes)
        for heat in range(heats-circles, 1, -1):
            tail.extend([heat]*lanes)
        heat_sequence = tail[:count-first_size] + [1]*first_size
    used = defaultdict(int)
    slots = {}
    for rank, (athlete, heat) in enumerate(zip(ranked(entries, orders), heat_sequence, strict=True), 1):
        index = used[heat]
        slots[athlete['id']] = {'heat':heat, 'lane':order[index], 'rank':rank, 'in_heat':index+1}
        used[heat] += 1
    return slots
