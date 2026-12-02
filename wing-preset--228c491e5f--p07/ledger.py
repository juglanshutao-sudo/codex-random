"""Validate a prompt book and replay physical copies, without touching the inputs."""
from collections import defaultdict
from itertools import groupby
import json
from pathlib import Path


class PlanError(ValueError):
    pass


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PlanError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def fields(record, required, optional=()):
    if not isinstance(record, dict):
        raise PlanError("expected a JSON object")
    missing = set(required) - record.keys()
    extra = record.keys() - set(required) - set(optional)
    if missing or extra:
        raise PlanError(f"missing fields {sorted(missing)}, unexpected fields {sorted(extra)}")


def label(value, field):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise PlanError(f"{field} must be nonempty text without surrounding whitespace")
    if any(ord(char) < 32 for char in value):
        raise PlanError(f"{field} contains a control character")


SCHEMAS = {
    'places': ('id name kind wing', ''),
    'props': ('id name preset home preset_by reset_by', ''),
    'cues': ('id name scene order', ''),
    'moves': ('id cue prop step operator from to', ''),
}


def load_plan(path):
    with Path(path).open(encoding='utf-8') as stream:
        return validate(json.load(stream, object_pairs_hook=unique_keys))


def validate(raw):
    fields(raw, ('production','title','revision',*SCHEMAS))
    plan = {}
    for key in ('production','title','revision'):
        label(raw[key], key)
        plan[key] = raw[key]
    for section, (required, optional) in SCHEMAS.items():
        rows = raw[section]
        if not isinstance(rows, list):
            raise PlanError(f"{section} must be a list")
        indexed = {}
        for i, row in enumerate(rows):
            try:
                fields(row, required.split(), optional.split())
                for k, v in row.items():
                    if k in ('step','order'):
                        if type(v) is not int or v < 1:
                            raise PlanError(f"{k} must be a positive integer")
                    else:
                        label(v, k)
                if row['id'] in indexed:
                    raise PlanError(f"duplicate ID {row['id']}")
                indexed[row['id']] = row.copy()
            except PlanError as exc:
                raise PlanError(f"{section}[{i}]: {exc}") from exc
        plan[section] = indexed
    places = plan['places']
    for k, row in places.items():
        if row['kind'] not in ('person','station','stage') or row['wing'] not in ('left','right','none'):
            raise PlanError(f"place {k}: invalid kind or wing")
    cue_orders = [row['order'] for row in plan['cues'].values()]
    if len(cue_orders) != len(set(cue_orders)):
        raise PlanError("cue order must be unique; place simultaneous moves in one cue")
    def ref(row, key, table, person=False):
        value = row[key]
        if value not in plan[table] or person and plan[table][value]['kind'] != 'person':
            raise PlanError(f"{row['id']}: {key} references invalid {table} entry {value!r}")
    for row in plan['props'].values():
        for key in ('preset','home','preset_by','reset_by'):
            ref(row, key, 'places', key.endswith('_by'))
    for row in plan['moves'].values():
        for key in ('from','to','operator'):
            ref(row, key, 'places', key == 'operator')
        ref(row,'prop','props')
        ref(row,'cue','cues')
        if row['from'] == row['to']:
            raise PlanError(f"{row['id']}: a move must change custody")
    return plan


def replay(plan):
    order = {k: v['order'] for k, v in plan['cues'].items()}
    moves = sorted(plan['moves'].values(),
                   key=lambda m: (order[m['cue']], m['step'], m['prop'], m['id']))
    states = {p: dict(position=row['preset'], last=None, conflict=None)
              for p, row in plan['props'].items()}
    trace = {}
    for (_, _, prop), group in groupby(moves, key=lambda m:(m['cue'], m['step'], m['prop'])):
        simultaneous = list(group)
        state = states[prop]
        start = state.copy()
        for move in simultaneous:
            if len(simultaneous) > 1:
                status = 'collision'
            elif start['position'] != move['from']:
                status = 'conditional-mismatch' if start['conflict'] else 'mismatch'
            else:
                status = 'conditional' if start['conflict'] else 'ok'
            if status == 'ok':
                state.update(position=move['to'], last=move['id'])
            elif status == 'conditional':
                state['position'] = move['to']
            elif not state['conflict']:
                state['conflict'] = simultaneous[0]['id']
            trace[move['id']] = dict(move=move, status=status, before=start.copy(), after=state.copy())
    return dict(trace=trace, final=states)
