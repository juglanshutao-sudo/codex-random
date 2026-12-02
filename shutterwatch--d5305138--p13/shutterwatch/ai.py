"""Evidence-limited guards: dated investigation, local reports and perimeter duty."""
from __future__ import annotations
from dataclasses import dataclass, field
from .coordination import perimeter_posts
from .perception import DIRS, distance

FRESH_TICKS = 8
SOUND_LIFETIME = 18
SIGHT_LIFETIME = 24
REPORT_MAX_AGE = 12


@dataclass
class Observation:
    seen: tuple[int, int] | None = None
    visibility: int = 0
    noises: list[dict] = field(default_factory=list)
    reports: list[dict] = field(default_factory=list)
    terrain: tuple[str, ...] = ()  # Immutable blueprint; no dynamic entities.


def make_guard(ident, pos, facing, patrol, seed=0, pace=2, team=()):
    return {'id': ident, 'pos': list(pos), 'facing': facing,
        'patrol': [list(p) for p in patrol], 'patrol_index': 0, 'mode': 'patrol',
        'suspicion': 0, 'target': None, 'evidence': 'none', 'evidence_tick': -999,
        'search_until': 0, 'next_move': 2+seed % 2, 'pace': pace, 'report_after': 0,
        'search_index': seed % 4, 'seen_ticks': 0, 'door_wait': 0, 'report_count': 0,
        'role': 'patrol', 'case': None, 'post': None, 'phase': None,
        'assignment_count': 0, 'team': sorted(team)}


def _case(source, origin, anchor, tick, kind, strength, expires=None, slot=0):
    lifetime = SIGHT_LIFETIME if kind == 'sight' else SOUND_LIFETIME
    return {'id': f'{source}:{tick}:{anchor[0]},{anchor[1]}', 'source': source,
            'origin': list(origin), 'anchor': list(anchor), 'evidence_tick': tick,
            'kind': kind, 'strength': strength,
            'expires': min(tick+lifetime, expires if expires is not None else tick+lifetime),
            'slot': slot}


def _better(candidate, current):
    if current is None:
        return True
    def rank(case):
        return case['evidence_tick'], case['kind'] == 'sight', case['strength']
    if rank(candidate) != rank(current):
        return rank(candidate) > rank(current)
    return candidate['source'] < current['source']


def _adopt(guard, case, role, evidence):
    previous = guard['case']
    if role == 'perimeter' and (guard['role'] != role or previous is None or previous['id'] != case['id']):
        guard['assignment_count'] += 1
    guard.update(case=case, role=role, target=list(case['anchor']), post=None,
                 evidence=evidence, evidence_tick=case['evidence_tick'], phase=None)


def _release(guard):
    guard.update(case=None, role='patrol', target=None, post=None, phase=None, mode='return')


def decide(guard, observation, navigation, tick):
    """Mutate one guard; return (terrain step, dated outgoing report).

    Only direct observations create reports. Received cases retain original age
    and expiry. Navigation never receives a live, unobserved player coordinate.
    """
    report, fresh = None, False
    if observation.seen is not None:
        case = _case(guard['id'], guard['pos'], observation.seen, tick, 'sight', observation.visibility)
        _adopt(guard, case, 'investigator', 'sight')
        guard['suspicion'] = min(100, guard['suspicion']+observation.visibility)
        guard['seen_ticks'] += 1
        guard['mode'] = 'chase' if guard['suspicion'] >= 100 else 'suspicious'
        fresh = True
    else:
        guard['seen_ticks'] = 0
        if guard['mode'] == 'chase':
            guard['mode'] = 'investigate'
        protected_sight = guard['evidence'] == 'sight' and tick-guard['evidence_tick'] < 3
        if observation.noises and not protected_sight:
            noise = max(observation.noises, key=lambda n: (n['energy'], n['pos'][1], n['pos'][0]))
            case = _case(guard['id'], guard['pos'], noise['pos'], tick, noise.get('kind', 'sound'), noise['energy'])
            _adopt(guard, case, 'investigator', case['kind'])
            guard['suspicion'] = min(79, max(guard['suspicion'], 24+3*noise['energy']))
            guard['mode'] = 'investigate'
            fresh = True
        if observation.reports and not protected_sight:
            for message in sorted(observation.reports, key=lambda r: (r['evidence_tick'], r['from']), reverse=True):
                age = tick-message['evidence_tick']
                if not 0 <= age <= REPORT_MAX_AGE:
                    continue
                recipients = message.get('recipients', [guard['id']])
                if guard['id'] not in recipients:
                    continue
                formation = message.get('formation', [])
                slot = formation.index(guard['id']) if guard['id'] in formation else sum(map(ord, guard['id'])) % 2
                candidate = _case(message['from'], message.get('origin', message['target']), message['target'],
                    message['evidence_tick'], message.get('kind', 'sound'), message.get('strength', 0),
                    message.get('expires'), slot)
                if guard['case'] is None and candidate['evidence_tick'] <= guard['evidence_tick']:
                    continue  # A completed search cannot be reopened by duplicate old evidence.
                if tick >= candidate['expires'] or not _better(candidate, guard['case']):
                    continue
                _adopt(guard, candidate, 'perimeter', 'report:'+message['from'])
                guard['suspicion'] = min(79, max(guard['suspicion'], 40))
                guard['mode'] = 'perimeter'
                fresh = True
        if not fresh:
            guard['suspicion'] = max(0, guard['suspicion']-3)

    case = guard['case']
    if case is not None and tick >= case['expires']:
        _release(guard)
        case = None
    if (fresh and guard['role'] == 'investigator' and guard['suspicion'] >= 45
            and tick >= guard['report_after'] and case is not None):
        report = {'from': guard['id'], 'origin': list(guard['pos']), 'target': list(case['anchor']),
                  'evidence_tick': case['evidence_tick'], 'kind': case['kind'], 'strength': case['strength'],
                  'expires': case['expires'], 'deliver': tick+2,
                  'formation': [ident for ident in guard['team'] if ident != guard['id']]}
        guard['report_after'] = tick+12
        guard['report_count'] += 1

    if case is not None:
        guard['phase'] = 'fresh' if tick-case['evidence_tick'] < FRESH_TICKS else 'aged'
    if guard['role'] == 'perimeter' and case is not None:
        radius = 3 if guard['phase'] == 'fresh' else 5
        posts = perimeter_posts(tuple(observation.terrain), tuple(case['anchor']), tuple(case['origin']), radius)
        if posts:
            post, facing = posts[case['slot'] % len(posts)]
            guard['post'] = list(post)
            target = list(post)
            guard['mode'] = 'watch' if guard['pos'] == target else 'perimeter'
            if guard['mode'] == 'watch':
                guard['facing'] = facing
                return None, report
        else:
            guard['post'] = None
            guard['mode'] = 'watch'
            if tick >= guard['next_move']:
                guard['facing'] = list(DIRS)[guard['search_index'] % 4]
                guard['search_index'] += 1
                guard['next_move'] = tick+guard['pace']
            return None, report
    else:
        target = guard['target']
        if guard['mode'] in ('suspicious', 'investigate') and target and guard['pos'] == target and not fresh:
            guard['mode'] = 'search'
            guard['search_until'] = min(tick+8, case['expires'] if case else tick+8)
        if guard['mode'] == 'search':
            if tick >= guard['search_until']:
                _release(guard)
            elif tick >= guard['next_move']:
                guard['facing'] = list(DIRS)[guard['search_index'] % 4]
                guard['search_index'] += 1
                guard['next_move'] = tick+guard['pace']
            return None, report
        if guard['mode'] in ('patrol', 'return'):
            route = guard['patrol']
            if guard['mode'] == 'return':
                guard['patrol_index'] = min(range(len(route)), key=lambda i: distance(guard['pos'], route[i]))
            target = route[guard['patrol_index']]
            if guard['pos'] == target:
                guard['mode'] = 'patrol'
                guard['patrol_index'] = (guard['patrol_index']+1) % len(route)
                target = route[guard['patrol_index']]

    if tick < guard['next_move'] or target is None:
        return None, report
    guard['next_move'] = tick+guard['pace']
    step = navigation(tuple(guard['pos']), tuple(target))
    if step:
        delta = step[0]-guard['pos'][0], step[1]-guard['pos'][1]
        guard['facing'] = next((name for name, direction in DIRS.items() if direction == delta), guard['facing'])
    return step, report
