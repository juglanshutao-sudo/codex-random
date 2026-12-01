"""Reconcile organizer revisions for a single, already addressed inbox."""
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
            groups[r.method, r.payload, r.summary].add(r.source)
        variants = [
            {'method': method, 'summary': summary, 'properties': list(properties),
             'sources': sorted(sources)}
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


def apply_series(master, instances):
    # A clean series cancellation invalidates older explicit overrides after re-invitation.
    barriers = [h for h in master['history'] if {v['method'] for v in h['variants']} == {'CANCEL'}]
    barrier = (barriers[0]['sequence'], barriers[0]['dtstamp']) if barriers else None
    for row in instances:
        if master['decision'] == 'conflict':
            row['decision'] = 'unresolved-series'
        elif master['decision'] == 'cancelled':
            row['decision'] = 'cancelled-by-series'
        elif barrier and (row['sequence'], row['dtstamp']) <= barrier:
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
        by_instance = defaultdict(list)
        for r in messages:
            by_instance[r.recurrence].append(r)
        ordered = [make_row(by_instance[key]) for key in sorted(by_instance, key=lambda k: k or ('', ''))]
        if ordered[0]['recurrence_id'] is None:
            apply_series(ordered[0], ordered[1:])
        rows.extend(ordered)
    return rows
