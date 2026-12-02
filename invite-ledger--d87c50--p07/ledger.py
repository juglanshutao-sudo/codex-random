"""Reconcile organizer revisions for a single, already addressed inbox."""
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from itertools import groupby


class InputError(ValueError):
    """Input cannot be represented by the ledger's supported profile."""


@dataclass(frozen=True)
class Record:
    uid: str
    recurrence: tuple[str, str] | None
    organizer: str
    sequence: int
    stamp: str
    method: str
    payload: tuple[str, ...]
    summary: str | None
    source: str
    start_kind: str | None = None
    component: int = 1

    @property
    def rank(self):
        return self.sequence, self.stamp


def make_row(records):
    first = records[0]
    history = []
    for (sequence, stamp), messages in groupby(
            sorted(records, key=lambda r: r.rank, reverse=True), key=lambda r: r.rank):
        groups = defaultdict(set)
        for r in messages:
            groups[r.method, r.payload, r.summary].add((r.source, r.component))
        variants = [
            {'method': method, 'summary': summary, 'properties': list(properties),
             'sources': sorted({path for path, _ in sources}),
             'components': [{'file': path, 'vevent': i} for path, i in sorted(sources)]}
            for (method, properties, summary), sources in sorted(groups.items())
        ]
        history.append({'sequence': sequence, 'dtstamp': stamp, 'variants': variants})
    head = history[0]
    variants = head['variants']
    decision = 'conflict'
    summary = None
    if len(variants) == 1:
        decision = 'active' if variants[0]['method'] == 'REQUEST' else 'cancelled'
        summary = variants[0]['summary']
    recurrence = None
    if first.recurrence:
        kind, value = first.recurrence
        recurrence = {'type': kind, 'value': value}
    return {'uid': first.uid, 'recurrence_id': recurrence, 'organizer': first.organizer,
            'sequence': head['sequence'], 'dtstamp': head['dtstamp'], 'decision': decision,
            'record_decision': decision, 'summary': summary, 'history': history}


def validate_identities(messages):
    """Find the master date form in force at each occurrence's revision."""
    by_rank = defaultdict(set)
    for r in messages:
        if r.recurrence is None and r.start_kind:
            by_rank[r.rank].add(r.start_kind)
    if not by_rank:
        return None
    ranks = sorted(by_rank)
    for r in messages:
        if r.recurrence is None:
            continue
        index = max(0, bisect_right(ranks, r.rank) - 1)
        forms = by_rank[ranks[index]]
        if forms != {r.recurrence[0]}:
            expected = ' or '.join(sorted(forms))
            raise InputError(f'{r.source} VEVENT[{r.component}]: {r.uid!r} RECURRENCE-ID {r.recurrence[0]} '
                             f'cannot be reconciled with master DTSTART {expected} at {ranks[index]}')
    changes = [new for old, new in zip(ranks, ranks[1:]) if by_rank[old] != by_rank[new]]
    return changes[-1] if changes else None


def apply_series(master, instances, type_change):
    # A clean series cancellation invalidates older explicit overrides after re-invitation.
    barriers = [h for h in master['history'] if {v['method'] for v in h['variants']} == {'CANCEL'}]
    barrier = (barriers[0]['sequence'], barriers[0]['dtstamp']) if barriers else None
    for row in instances:
        rank = (row['sequence'], row['dtstamp'])
        if master['decision'] == 'conflict':
            row['decision'] = 'unresolved-series'
        elif master['decision'] == 'cancelled':
            row['decision'] = 'cancelled-by-series'
        elif (barrier and rank <= barrier) or (type_change and rank < type_change):
            row['decision'] = 'inherits-master'
        if row['decision'] != row['record_decision']:
            row['summary'] = None


def reconcile(records):
    by_uid = defaultdict(list)
    for record in records:
        by_uid[record.uid].append(record)
    rows = []
    for uid, messages in sorted(by_uid.items()):
        owners = {r.organizer for r in messages}
        if len(owners) > 1:
            raise InputError(f"{uid!r}: multiple organizers: {', '.join(sorted(owners))}")
        type_change = validate_identities(messages)
        by_instance = defaultdict(list)
        for r in messages:
            by_instance[r.recurrence].append(r)
        ordered = [make_row(by_instance[key]) for key in sorted(by_instance, key=lambda k: k or ('', ''))]
        if ordered[0]['recurrence_id'] is None:
            apply_series(ordered[0], ordered[1:], type_change)
        rows.extend(ordered)
    return rows
