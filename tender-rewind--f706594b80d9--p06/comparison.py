"""Compare two publication-time states, preserving typed identities and release evidence."""
from collections import defaultdict
from copy import deepcopy

from core import Item, MISSING, as_of, load_packages, materialize, pointer, timeline
from jsonio import same


def covers(prefix, path):
    return prefix == path or path.startswith(prefix + '/')


def display(value):
    return None if value is MISSING else materialize(value)


def unchanged(left, right):
    if left is MISSING or right is MISSING:
        return left is right
    return same(materialize(left), materialize(right))


def inventory(state, path=()):
    for key, value in state.items():
        child = path + (key,)
        yield pointer(child), value
        if isinstance(value, dict):
            yield from inventory(value, child)


def walk(left, right, target, path=()):
    """Collapse new/retired keyed items, retaining leaf detail inside shared items."""
    name = pointer(path)
    if not (covers(name, target) or covers(target, name)):
        return
    a = {} if left is MISSING else left
    b = {} if right is MISSING else right
    item = path and isinstance(path[-1], Item)
    if item and (left is MISSING or right is MISSING) and covers(target, name):
        yield name, 'item', left, right
    elif isinstance(a, dict) and isinstance(b, dict) and (a or b):
        # Identifier ordering can change when an array is cleared and republished.
        old_order = [k.selector for k in a if isinstance(k, Item) and k in b]
        new_order = [k.selector for k in b if isinstance(k, Item) and k in a]
        if old_order != new_order and covers(target, name):
            yield name, 'shared_item_order', old_order, new_order
        for key in sorted(a.keys() | b.keys(), key=lambda k: pointer((k,))):
            yield from walk(a.get(key, MISSING), b.get(key, MISSING), target, path + (key,))
    elif covers(target, name) and not unchanged(left, right):
        yield name, 'field', left, right


def ancestors(path):
    parts = path.split('/')
    for i in range(2, len(parts)+1):
        yield '/'.join(parts[:i])


def source_index(events):
    """Index contributing release IDs at each ancestor so grouped item rows cite every source."""
    by_path = defaultdict(dict)
    for event in events:
        for parent in ancestors(event['path']):
            by_path[parent][event['release_id']] = None
    return by_path


def compare(files, ocid, start, end, target='', ties='reject'):
    lo, hi = as_of(start), as_of(end)
    if lo > hi:
        raise ValueError('--from must precede or equal --to')
    releases, notes = load_packages(files, ocid, hi)
    before_count = sum(r.time <= lo for r in releases)
    baseline = {}
    baseline_writes = {}
    between = []
    sources = {}
    for index, (release, state, events) in enumerate(timeline(releases, ties, notes), 1):
        rid = release.data['id']
        sources[rid] = dict(date=release.data['date'], tag=release.data['tag'],
                            source=release.location, package_uri=release.uri)
        events = [e for e in events if e['path'] != '/ocid']
        if index <= before_count:
            for event in events:
                if event['operation'] == 'remove':
                    baseline_writes.pop(event['path'], None)
                else:
                    baseline_writes[event['path']] = event
            if index == before_count:
                baseline = deepcopy(state)
        else:
            between.extend(events)

    target = target.rstrip('/')
    # The process identifier is recorded in the report header. Compiled metadata is derived.
    before = {k:v for k,v in baseline.items() if k != 'ocid'}
    after = {k:v for k,v in state.items() if k != 'ocid'}
    prior_sources = source_index(baseline_writes.values())
    window_sources = source_index(between)
    rank = {rid:i for i,rid in enumerate(sources)}
    rows = []
    for path, kind, a, b in walk(before, after, target):
        operation = 'add' if a is MISSING else 'remove' if b is MISSING else 'replace'
        rows.append(dict(path=path, kind=kind, operation=operation, before=display(a), after=display(b),
                         baseline_sources=sorted(prior_sources[path], key=rank.get),
                         interval_sources=list(window_sources[path])))

    old_fields, new_fields = dict(inventory(before)), dict(inventory(after))
    restored = []
    for path in sorted({event['path'] for event in between if covers(target,event['path'])}):
        a, b = old_fields.get(path, MISSING), new_fields.get(path, MISSING)
        if unchanged(a, b):
            restored.append(dict(path=path, exists=b is not MISSING, value=display(b),
                                 baseline_sources=sorted(prior_sources[path], key=rank.get),
                                 interval_sources=list(window_sources[path])))

    def endpoint(cutoff, count):
        return dict(cutoff=cutoff, eligible_releases=count,
                    last_release_id=releases[count-1].data['id'] if count else None)

    interval_ids = [r.data['id'] for r in releases[before_count:]]
    cited = set(interval_ids)
    for row in rows + restored:
        cited.update(row['baseline_sources'])
    if before_count:
        cited.add(releases[before_count-1].data['id'])
    return dict(ocid=ocid, field_path=target or '/', start=endpoint(start,before_count),
                end=endpoint(end,len(releases)), status='changed' if rows else 'unchanged',
                changes=rows, restored=restored, interval_release_ids=interval_ids,
                sources={rid:source for rid,source in sources.items() if rid in cited},
                diagnostics=notes)
