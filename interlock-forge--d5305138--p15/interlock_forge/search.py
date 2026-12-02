"""Resumable FIFO graph search with explicit, atomic search work.

The visited map is exactly reconstructible from the ordered node table. A
pending admission is retained when the state cap is reached: its collision
query is never repeated on resume. No Python execution objects are serialized.
"""
from collections import deque
import copy
import hashlib
import json
import math
import time

from . import __version__
from .model import DIRS, validate_recipe
from .solver import Space, _describe

ENGINE_VERSION = 'integer-axial-fifo-2'
WORK_KEYS = ('units', 'expanded', 'candidate_queries', 'ray_queries',
             'group_queries', 'admissions', 'duplicates', 'blocked',
             'radius_clips', 'depth_clips', 'strict_checks', 'strict_rejections')


class CheckpointError(ValueError):
    """An invalid, incompatible or stale search checkpoint."""


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{name}: integer >= {minimum} required')
    return value


def _finite(value, name, minimum=0, strict=False):
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum or strict and value == minimum:
        raise ValueError(f'{name}: finite number {">" if strict else ">="} {minimum} required')
    return value


def _state(mask, flat):
    return mask, tuple(tuple(flat[k:k+3]) for k in range(0, len(flat), 3))


def _flat(state):
    return [x for offset in state[1] for x in offset]


def _group(mask, n):
    return tuple(i for i in range(n) if mask >> i & 1)


def _motion(action, space):
    kind, mask, direction, distance = action
    d = DIRS[direction]
    axis = next(k for k in range(3) if d[k])
    return {'kind': 'remove' if kind == 0 else 'prepare',
            'pieces': [space.ids[i] for i in _group(mask, space.n)],
            'axis': 'xyz'[axis], 'distance': distance * d[axis]}


def _policy(space, state):
    stage = space.n - state[0].bit_count()
    goals = space.r['goals']
    order = goals.get('removal_order', [])
    wanted = order[stage] if stage < len(order) else goals.get('first_key') if stage == 0 else None
    strict = stage < goals.get('recursive_depth', 0)
    if strict:
        key = space.recursive_key(state)
        if key is None or wanted is not None and wanted != key:
            return None, True, False
        wanted = key
    return space.ids.index(wanted) if wanted is not None else None, strict, True


def _schedule(space, state, max_group, required, strict):
    candidates = []
    for i in range(space.n):
        if state[0] >> i & 1 and (required is None or i == required):
            candidates.extend([0, 1 << i, direction] for direction in range(6))
    if not strict:
        for group in space.groups(state[0], max_group):
            mask = sum(1 << i for i in group)
            candidates.extend([1, mask, direction] for direction in range(6))
    return candidates


class SearchTask:
    def __init__(self, space, first_only=False):
        # Row = [active mask, flattened offsets, parent index, action, depth].
        self.first_only = first_only
        self.nodes = [[space.start[0], _flat(space.start), -1, None, 0]]
        self.visited = {space.start: 0}
        self.queue = deque([0])
        self.expanded_ids = []
        self.current = None
        self.pending = None
        self.found = None
        self.status = 'running'
        self.work = {key: 0 for key in WORK_KEYS}

    def normalize(self):
        if self.status != 'running':
            return
        if self.current is not None and self.pending is None and self.current['cursor'] == len(self.current['candidates']):
            self.current = None
        if self.current is None and not self.queue:
            self.status = 'exhausted'

    def block_reason(self, limits):
        if self.pending is not None and len(self.nodes) >= limits['max_states']:
            return 'state_budget'
        if self.current is None and self.work['expanded'] >= limits['max_nodes']:
            return 'node_budget'
        return None

    def step(self, space, problem):
        """Exactly one completed atomic unit. Caller checks all budgets first."""
        w = self.work
        if self.pending is not None:
            row = self.pending
            state = _state(row[0], row[1])
            index = len(self.nodes)
            self.nodes.append(row)
            self.visited[state] = index
            self.pending = None
            w['admissions'] += 1
            if self.first_only and row[0].bit_count() < space.n or row[0] == 0:
                self.found = index
                self.status = 'solved'
            else:
                self.queue.append(index)
        elif self.current is None:
            index = self.queue.popleft()
            self.expanded_ids.append(index)
            w['expanded'] += 1
            row = self.nodes[index]
            if row[4] >= problem['max_depth']:
                w['depth_clips'] += 1
            else:
                state = _state(row[0], row[1])
                required, strict, accepted = _policy(space, state)
                w['strict_checks'] += int(strict)
                if not accepted:
                    w['strict_rejections'] += 1
                else:
                    self.current = {'node': index, 'cursor': 0,
                                    'required': required, 'strict': strict,
                                    'candidates': _schedule(space, state, problem['max_group'], required, strict)}
        else:
            cur = self.current
            parent = cur['node']
            row = self.nodes[parent]
            state = _state(row[0], row[1])
            kind, mask, direction = cur['candidates'][cur['cursor']]
            cur['cursor'] += 1
            w['candidate_queries'] += 1
            group = _group(mask, space.n)
            d = DIRS[direction]
            nxt = None
            distance = 1
            if kind == 0:
                w['ray_queries'] += 1
                distance = space.ray(state, group[0], d)
                if distance is not None:
                    nxt = space.canonical(state[0] & ~mask, state[1])
                else:
                    w['blocked'] += 1
            else:
                w['group_queries'] += 1
                if not space.legal(state, group, d):
                    w['blocked'] += 1
                else:
                    nxt = space.advance(state, group, d)
                    if any(abs(x) > problem['radius'] for i, off in enumerate(nxt[1]) if nxt[0] >> i & 1 for x in off):
                        w['radius_clips'] += 1
                        nxt = None
            if nxt is not None:
                if nxt in self.visited:
                    w['duplicates'] += 1
                else:
                    self.pending = [nxt[0], _flat(nxt), parent,
                                    [kind, mask, direction, distance], row[4] + 1]
        w['units'] += 1

    def moves(self, space):
        if self.found is None:
            return []
        path = []
        index = self.found
        while index != 0:
            row = self.nodes[index]
            path.append(_motion(row[3], space))
            index = row[2]
        return list(reversed(path))

    def payload(self):
        return {'first_only': self.first_only, 'nodes': copy.deepcopy(self.nodes),
                'queue': list(self.queue), 'expanded_ids': list(self.expanded_ids),
                'current': copy.deepcopy(self.current), 'pending': copy.deepcopy(self.pending),
                'found': self.found, 'status': self.status, 'work': dict(self.work)}


class SearchSession:
    """Full/first-release search state with cumulative resource allowances."""
    def __init__(self, recipe, *, mode='analysis', max_nodes=50000,
                 max_states=100000, max_work=5000000, max_seconds=30,
                 max_depth=40, radius=6, max_group=None):
        started = time.monotonic()
        self.recipe = validate_recipe(recipe)
        self.recipe.pop('analysis', None)
        self.space = Space(self.recipe)
        if mode not in ('analysis', 'full', 'first'):
            raise ValueError('mode must be analysis, full or first')
        self.mode = mode
        self.problem = {'max_depth': _integer(max_depth, 'max_depth'),
                        'radius': _integer(radius, 'radius'),
                        'max_group': self.space.n - 1 if max_group is None else _integer(max_group, 'max_group', 1)}
        if self.problem['max_group'] >= self.space.n:
            raise ValueError('max_group must be in 1..piece_count-1')
        self.limits = {'max_nodes': _integer(max_nodes, 'max_nodes'),
                       'max_states': _integer(max_states, 'max_states', 1),
                       'max_work': _integer(max_work, 'max_work'),
                       'max_seconds': _finite(max_seconds, 'max_seconds', strict=True)}
        first_flags = [False, True] if mode == 'analysis' else [mode == 'first']
        self.tasks = [SearchTask(self.space, flag) for flag in first_flags]
        self.phase = 0
        initial = self.space.mobility(self.space.start, self.problem['max_group'])
        self.initial = {'single_moves': sum(len(g) == 1 for g, d in initial),
                        'group_moves': sum(len(g) > 1 for g, d in initial)}
        self.elapsed_search_seconds = 0.0
        self.runtime = {'geometry_rebuilds': 1, 'checkpoint_loads': 0,
                        'parent_edges_validated': 0, 'policy_states_validated': 0,
                        'setup_seconds': time.monotonic() - started}
        self.last_stop = 'not_started'
        self.loaded_path = None
        self.loaded_file_sha256 = None

    @property
    def work_units(self):
        return sum(t.work['units'] for t in self.tasks)

    def extend(self, *, add_nodes=0, add_states=0, add_work=0, add_seconds=0):
        additions = {'max_nodes': _integer(add_nodes, 'add_nodes'),
                     'max_states': _integer(add_states, 'add_states'),
                     'max_work': _integer(add_work, 'add_work'),
                     'max_seconds': _finite(add_seconds, 'add_seconds')}
        updated = {key: self.limits[key] + value for key, value in additions.items()}
        _finite(updated['max_seconds'], 'max_seconds', strict=True)
        self.limits = updated

    def _normalize(self):
        while self.phase < len(self.tasks):
            self.tasks[self.phase].normalize()
            if self.tasks[self.phase].status == 'running':
                break
            self.phase += 1

    def run(self, *, pause_after=None, stop_requested=None, clock=time.monotonic):
        if pause_after is not None:
            _integer(pause_after, 'pause_after')
        begin = clock()
        before = self.work_units
        self._normalize()
        if self.phase == len(self.tasks):
            self.last_stop = 'complete'
            return self.result()
        while True:
            self._normalize()
            if self.phase == len(self.tasks):
                self.last_stop = 'complete'
                break
            if stop_requested is not None and stop_requested():
                self.last_stop = 'interrupt_pause'
                break
            if pause_after is not None and self.work_units - before >= pause_after:
                self.last_stop = 'manual_pause'
                break
            if self.elapsed_search_seconds + clock() - begin >= self.limits['max_seconds']:
                self.last_stop = 'time_budget'
                break
            if self.work_units >= self.limits['max_work']:
                self.last_stop = 'work_budget'
                break
            task = self.tasks[self.phase]
            blocked = task.block_reason(self.limits)
            if blocked:
                self.last_stop = blocked
                break
            task.step(self.space, self.problem)
        self.elapsed_search_seconds += max(0, clock() - begin)
        return self.result()

    def _task_result(self, task):
        moves = task.moves(self.space)
        solved = task.status == 'solved'
        reason = 'certificate_found' if solved else 'frontier_exhausted' if task.status == 'exhausted' else self.last_stop
        result = {'schema': 1, 'recipe_hash': self.recipe['fingerprint'],
                  'solver': ENGINE_VERSION, 'bounds': {**self.problem, **self.limits},
                  'initial_single_moves': self.initial['single_moves'],
                  'initial_group_moves': self.initial['group_moves'],
                  'motion_model': 'integer axial translations, no rotation; extracted parts set aside',
                  'status': 'solved' if solved else 'unknown', 'reason': reason,
                  'expanded': task.work['expanded'], 'discovered': len(task.nodes),
                  'frontier': len(task.queue), 'active_expansion': task.current is not None,
                  'pending_admission': task.pending is not None,
                  'clipped': {'depth': task.work['depth_clips'], 'radius': task.work['radius_clips']},
                  'moves': moves, 'work': dict(task.work),
                  'discovery_digest_sha256': hashlib.sha256(canonical_json([[row[0], row[1]] for row in task.nodes])).hexdigest(),
                  'parent_digest_sha256': hashlib.sha256(canonical_json([[row[2], row[3], row[4]] for row in task.nodes])).hexdigest()}
        if solved:
            result['metrics'] = _describe(self.space, moves)
            result['partial'] = task.first_only
            goals = self.recipe['goals']
            result['targets'] = {'first_key': goals.get('first_key'),
                                 'removal_order': goals.get('removal_order', []),
                                 'min_first_level': goals.get('min_first_level', 0),
                                 'recursive_depth': goals.get('recursive_depth', 0)}
            result['targets_met'] = None
        return result

    def result(self):
        results = [self._task_result(task) for task in self.tasks]
        out = copy.deepcopy(results[0])
        finished = self.phase == len(self.tasks)
        if self.mode == 'analysis':
            first = results[1]
            fr = {k: first[k] for k in ('status', 'expanded', 'reason', 'clipped')}
            fr.update(minimum_level=len(first['moves']) if first['status'] == 'solved' else None,
                      witness=first['moves'],
                      minimum_proven=first['status'] == 'solved' and not any(first['clipped'].values()),
                      scope='declared integer axial move set, goals and group-size bound; no spatial clipping before first release')
            out['first_release'] = fr
            if not finished:
                out['status'] = 'unknown'
                out['reason'] = self.last_stop
                out['moves'] = []
                out.pop('metrics', None)
                out.pop('targets_met', None)
            elif out['status'] == 'solved':
                goals = self.recipe['goals']
                out['targets_met'] = fr['minimum_level'] is not None and (goals.get('min_first_level', 0) == 0 or fr['minimum_proven'] and fr['minimum_level'] >= goals['min_first_level']) and out['metrics']['recursive_prefix_depth'] >= goals.get('recursive_depth', 0)
        out.update(finished=finished, resumable=not finished,
                   active_phase=('complete' if finished else 'first_release' if self.tasks[self.phase].first_only else 'full_disassembly'),
                   elapsed_seconds=round(self.elapsed_search_seconds, 6),
                   session_work_units=self.work_units, runtime=copy.deepcopy(self.runtime),
                   search_tasks=[{'kind': 'first_release' if task.first_only else 'full_disassembly',
                                  **{k: result[k] for k in ('status', 'reason', 'expanded', 'discovered', 'frontier', 'active_expansion', 'pending_admission', 'work', 'discovery_digest_sha256', 'parent_digest_sha256')}}
                                 for task, result in zip(self.tasks, results)])
        return out

    def logical_state(self):
        """Deterministic mathematical state; excludes clocks and load overhead."""
        return {'mode': self.mode, 'problem': dict(self.problem),
                'recipe_hash': self.recipe['fingerprint'], 'phase': self.phase,
                'initial': dict(self.initial), 'tasks': [task.payload() for task in self.tasks]}

    def payload(self):
        return {'engine_version': ENGINE_VERSION, 'software_version': __version__,
                'recipe': copy.deepcopy(self.recipe), 'mode': self.mode,
                'problem': dict(self.problem), 'limits': dict(self.limits),
                'phase': self.phase, 'initial': dict(self.initial),
                'tasks': [task.payload() for task in self.tasks],
                'elapsed_search_seconds': self.elapsed_search_seconds,
                'runtime': copy.deepcopy(self.runtime), 'last_stop': self.last_stop}

    def save(self, path):
        from .checkpoint import save_checkpoint
        return save_checkpoint(self, path)

    @classmethod
    def load(cls, path, recipe=None, *, expected_config=None, max_raw_bytes=512 * 1024 * 1024):
        from .checkpoint import load_checkpoint
        return load_checkpoint(path, recipe, expected_config=expected_config, max_raw_bytes=max_raw_bytes)


def _verify_row(row, index, nodes, space, problem, policy_cache, checks):
    if not isinstance(row, list) or len(row) != 5:
        raise CheckpointError('node row must contain mask, offsets, parent, action and depth')
    mask, flat, parent, action, depth = row
    _integer(mask, 'active mask')
    if mask >= 1 << space.n or not isinstance(flat, list) or len(flat) != 3 * space.n or any(type(x) is not int or abs(x) > 2 * problem['radius'] for x in flat):
        raise CheckpointError('invalid node mask or bounded integer offsets')
    _integer(depth, 'node depth')
    if depth > problem['max_depth']:
        raise CheckpointError('node exceeds depth bound')
    state = _state(mask, flat)
    if space.canonical(mask, state[1]) != state:
        raise CheckpointError('node is not canonical or contains inactive offsets')
    if index == 0:
        if state != space.start or type(parent) is not int or parent != -1 or action is not None or depth != 0:
            raise CheckpointError('invalid root node')
        return state
    if type(parent) is not int or not 0 <= parent < index or depth != nodes[parent][4] + 1:
        raise CheckpointError('invalid parent index or depth relation')
    if not isinstance(action, list) or len(action) != 4 or any(type(x) is not int for x in action):
        raise CheckpointError('invalid parent action')
    kind, groupmask, direction, distance = action
    prior = _state(nodes[parent][0], nodes[parent][1])
    if kind not in (0, 1) or not 0 <= direction < 6 or distance < 1 or groupmask < 1 or groupmask & ~prior[0]:
        raise CheckpointError('invalid action kind, direction, distance or active group')
    group = _group(groupmask, space.n)
    if parent not in policy_cache:
        policy_cache[parent] = _policy(space, prior)
        checks['policy_states_validated'] += 1
    required, strict, accepted = policy_cache[parent]
    if not accepted:
        raise CheckpointError('child of a rejected strict-prefix state')
    if kind == 0:
        if len(group) != 1 or required is not None and group[0] != required or space.ray(prior, group[0], DIRS[direction]) != distance:
            raise CheckpointError('invalid extraction parent edge')
        expected = space.canonical(prior[0] & ~groupmask, prior[1])
    else:
        if strict or not len(group) < prior[0].bit_count() or len(group) > problem['max_group'] or distance != 1 or not space.legal(prior, group, DIRS[direction]):
            raise CheckpointError('invalid group parent edge')
        expected = space.advance(prior, group, DIRS[direction])
        if any(abs(x) > problem['radius'] for i, off in enumerate(expected[1]) if expected[0] >> i & 1 for x in off):
            raise CheckpointError('group edge exceeds radius bound')
    if state != expected:
        raise CheckpointError('parent action does not produce child state')
    checks['parent_edges_validated'] += 1
    return state


def restore_payload(body, recipe=None, expected_config=None):
    """Validate structural and parent-edge invariants, without redoing BFS."""
    started = time.monotonic()
    if not isinstance(body, dict) or body.get('engine_version') != ENGINE_VERSION or body.get('software_version') != __version__:
        raise CheckpointError('incompatible checkpoint engine/software version')
    saved_recipe = validate_recipe(body.get('recipe'))
    if recipe is not None and validate_recipe(recipe)['fingerprint'] != saved_recipe['fingerprint']:
        raise CheckpointError('checkpoint recipe content fingerprint mismatch')
    problem = body.get('problem')
    limits = body.get('limits')
    if not isinstance(problem, dict) or set(problem) != {'max_depth', 'radius', 'max_group'} or not isinstance(limits, dict) or set(limits) != {'max_nodes', 'max_states', 'max_work', 'max_seconds'}:
        raise CheckpointError('invalid problem configuration or resource limits')
    if expected_config is not None:
        if not isinstance(expected_config, dict) or any(k not in problem or type(v) is not int or problem[k] != v for k, v in expected_config.items()):
            raise CheckpointError('checkpoint search configuration mismatch; start a new search')
    # The constructor's geometry/cache work is real load overhead, never added to search counters.
    session = SearchSession(saved_recipe, mode=body.get('mode'), **problem, **limits)
    initial = body.get('initial')
    if not isinstance(initial, dict) or set(initial) != set(session.initial) or any(type(v) is not int for v in initial.values()) or initial != session.initial:
        raise CheckpointError('initial mobility metadata mismatch')
    rows = body.get('tasks')
    if not isinstance(rows, list) or len(rows) != len(session.tasks):
        raise CheckpointError('wrong number of search tasks')
    checks = {'parent_edges_validated': 0, 'policy_states_validated': 0}
    for saved, task in zip(rows, session.tasks):
        if not isinstance(saved, dict) or type(saved.get('first_only')) is not bool or saved['first_only'] != task.first_only:
            raise CheckpointError('task objective mismatch')
        nodes = saved.get('nodes')
        if not isinstance(nodes, list) or not nodes or len(nodes) > limits['max_states']:
            raise CheckpointError('invalid or over-budget node table')
        visited = {}; policy_cache = {}
        for index, row in enumerate(nodes):
            state = _verify_row(row, index, nodes, session.space, problem, policy_cache, checks)
            if state in visited:
                raise CheckpointError('duplicate visited state')
            if index and row[4] < nodes[index-1][4]:
                raise CheckpointError('discovery depths violate FIFO ordering')
            visited[state] = index
        work = saved.get('work')
        if not isinstance(work, dict) or set(work) != set(WORK_KEYS):
            raise CheckpointError('invalid work counter schema')
        for key, value in work.items():
            _integer(value, 'work.' + key)
        if work['admissions'] != len(nodes) - 1 or work['expanded'] > limits['max_nodes'] or work['units'] != work['expanded'] + work['candidate_queries'] + work['admissions'] or work['candidate_queries'] != work['ray_queries'] + work['group_queries']:
            raise CheckpointError('inconsistent accumulated search work')
        expanded = saved.get('expanded_ids')
        if not isinstance(expanded, list) or any(type(v) is not int for v in expanded) or expanded != list(range(work['expanded'])) or len(expanded) > len(nodes):
            raise CheckpointError('invalid expansion order')
        status = saved.get('status'); found = saved.get('found')
        if status not in ('running', 'solved', 'exhausted'):
            raise CheckpointError('invalid task status')
        if status == 'solved':
            if type(found) is not int or found != len(nodes)-1 or found in expanded or (nodes[found][0].bit_count() != session.space.n-1 if task.first_only else nodes[found][0] != 0):
                raise CheckpointError('invalid solved task terminal')
        elif found is not None:
            raise CheckpointError('unfinished task has a solved node')
        if any(row[0] == 0 or task.first_only and row[0].bit_count() < session.space.n for i, row in enumerate(nodes) if i != found):
            raise CheckpointError('unmarked terminal node')
        queue = saved.get('queue')
        expected_queue = [i for i in range(len(nodes)) if i >= work['expanded'] and i != found]
        if not isinstance(queue, list) or any(type(v) is not int for v in queue) or queue != expected_queue:
            raise CheckpointError('frontier missing, duplicated or out of FIFO order')
        current = saved.get('current')
        if current is not None:
            if not isinstance(current, dict) or set(current) != {'node', 'cursor', 'required', 'strict', 'candidates'} or type(current.get('node')) is not int or not expanded or current['node'] != expanded[-1]:
                raise CheckpointError('invalid active expansion')
            node = current['node']; state = _state(nodes[node][0], nodes[node][1])
            if nodes[node][4] >= problem['max_depth']:
                raise CheckpointError('active expansion exceeds depth bound')
            if node not in policy_cache:
                policy_cache[node] = _policy(session.space, state); checks['policy_states_validated'] += 1
            required, strict, accepted = policy_cache[node]
            candidates = current['candidates']
            integer_schedule = isinstance(candidates, list) and all(isinstance(c, list) and len(c) == 3 and all(type(v) is int for v in c) for c in candidates)
            if not accepted or current['required'] is not None and type(current['required']) is not int or current['required'] != required or type(current['strict']) is not bool or current['strict'] != strict or not integer_schedule or candidates != _schedule(session.space, state, problem['max_group'], required, strict):
                raise CheckpointError('active expansion policy/candidate schedule mismatch')
            _integer(current['cursor'], 'candidate cursor')
            if current['cursor'] > len(current['candidates']) or current['cursor'] > work['candidate_queries']:
                raise CheckpointError('candidate cursor out of range')
        pending = saved.get('pending')
        if pending is not None:
            if status != 'running' or current is None or current['cursor'] == 0:
                raise CheckpointError('pending admission without active candidate')
            state = _verify_row(pending, len(nodes), nodes, session.space, problem, policy_cache, checks)
            if state in visited or pending[2] != current['node'] or pending[3][:3] != current['candidates'][current['cursor']-1]:
                raise CheckpointError('pending candidate mismatch or duplicate')
        if work['candidate_queries'] != work['blocked'] + work['radius_clips'] + work['duplicates'] + work['admissions'] + int(pending is not None):
            raise CheckpointError('candidate accounting does not balance')
        if status == 'exhausted' and (queue or current is not None or pending is not None):
            raise CheckpointError('exhausted task retains unfinished work')
        task.nodes = copy.deepcopy(nodes); task.visited = visited; task.queue = deque(queue)
        task.expanded_ids = list(expanded); task.current = copy.deepcopy(current)
        task.pending = copy.deepcopy(pending); task.found = found; task.status = status; task.work = dict(work)
    phase = _integer(body.get('phase'), 'analysis phase')
    if phase > len(session.tasks) or any(t.status == 'running' for t in session.tasks[:phase]) or any(t.work['units'] != 0 for t in session.tasks[phase+1:]):
        raise CheckpointError('inconsistent analysis phase')
    if phase < len(session.tasks) and session.tasks[phase].status != 'running':
        raise CheckpointError('analysis phase does not identify running task')
    session.phase = phase
    if session.work_units > limits['max_work']:
        raise CheckpointError('search work exceeds recorded allowance')
    session.elapsed_search_seconds = _finite(body.get('elapsed_search_seconds'), 'elapsed search time')
    runtime = body.get('runtime')
    if not isinstance(runtime, dict) or set(runtime) != {'geometry_rebuilds', 'checkpoint_loads', 'parent_edges_validated', 'policy_states_validated', 'setup_seconds'}:
        raise CheckpointError('invalid recovery accounting')
    for key in ('geometry_rebuilds', 'checkpoint_loads', 'parent_edges_validated', 'policy_states_validated'):
        _integer(runtime[key], key)
    _finite(runtime['setup_seconds'], 'setup_seconds')
    if runtime['geometry_rebuilds'] != runtime['checkpoint_loads'] + 1:
        raise CheckpointError('inconsistent geometry rebuild accounting')
    session.runtime = dict(runtime)
    session.runtime['checkpoint_loads'] += 1; session.runtime['geometry_rebuilds'] += 1
    for key, value in checks.items():session.runtime[key] += value
    session.runtime['setup_seconds'] += time.monotonic() - started
    if body.get('last_stop') not in ('not_started', 'complete', 'manual_pause', 'interrupt_pause', 'time_budget', 'work_budget', 'state_budget', 'node_budget'):
        raise CheckpointError('invalid last stop reason')
    session.last_stop = body['last_stop']
    return session
