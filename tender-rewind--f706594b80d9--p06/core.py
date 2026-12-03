"""Derive a compiled OCDS release and a change history from one OCID's releases."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import json
import re

from jsonio import encode, read, same

SCHEMA = json.loads(Path(__file__).with_name('resources').joinpath('release-schema-1.1.5.json').read_text())
MISSING = object()
STAMP = re.compile(r'(\d{4}-\d{2}-\d{2})[Tt](\d{2}:\d{2}:\d{2})(\.\d+)?([Zz]|[+-]\d{2}:\d{2})\Z', re.ASCII)


def instant(value):
    m = STAMP.fullmatch(value) if isinstance(value, str) else None
    if not m:
        raise ValueError(f'expected RFC 3339 time with offset, got {value!r}')
    day, clock, fraction, offset = m.groups()
    if offset.upper() != 'Z' and (int(offset[1:3]) > 23 or int(offset[4:]) > 59):
        raise ValueError(f'invalid UTC offset in {value!r}')
    zone = '+00:00' if offset.upper() == 'Z' else offset
    dt = datetime.fromisoformat(f'{day}T{clock}{zone}')
    return int(dt.timestamp()), Decimal(fraction or '0')


def as_of(value):
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value, re.ASCII):
        second, _ = instant(value + 'T23:59:59Z')
        return second, Decimal(1)
    return instant(value)


@dataclass(frozen=True)
class Item:
    selector: str


def pointer(path):
    def escape(key):
        text = key.selector if isinstance(key, Item) else key
        return text.replace('~', '~0').replace('/', '~1')
    return ''.join('/' + escape(key) for key in path)


def resolve(schema):
    if '$ref' in schema:
        return SCHEMA['definitions'][schema['$ref'].rsplit('/', 1)[1]]
    return schema


def field(schema, key, path):
    if key in schema.get('properties', {}):
        return resolve(schema['properties'][key])
    for pattern, child in schema.get('patternProperties', {}).items():
        if re.fullmatch(pattern, key):
            return resolve(child)
    raise ValueError(f'{pointer(path)} is outside the OCDS 1.1.5 core profile')


def literal_type(value):
    if value is None:
        return 'null'
    if isinstance(value, bool):
        return 'boolean'
    if isinstance(value, int):
        return 'integer'
    if isinstance(value, Decimal):
        return 'number'
    if isinstance(value, dict):
        return 'object'
    if isinstance(value, list):
        return 'array'
    return 'string'


def check_type(value, schema, path):
    kind = literal_type(value)
    types = schema.get('type', [])
    types = [types] if isinstance(types, str) else types
    if types and kind not in types and not (kind == 'integer' and 'number' in types):
        raise ValueError(f'{pointer(path)} expects {" or ".join(types)}, received {kind}')


def check_literal(value, schema, path):
    check_type(value, schema, path)
    if isinstance(value, dict) and 'properties' in schema:
        for key, v in value.items():
            check_literal(v, field(schema, key, path + (key,)), path + (key,))
    if isinstance(value, list) and 'items' in schema:
        item_schema = resolve(schema['items'])
        for n, v in enumerate(value):
            check_literal(v, item_schema, path + (str(n),))


def changes(value, schema, path, release_id):
    """Yield writes to stable field paths. None means remove this field and descendants."""
    if value is None:
        yield path, None
        return
    check_type(value, schema, path)
    if isinstance(value, dict):
        for key, child in sorted(value.items()):
            p = path + (key,)
            subschema = field(schema, key, p)
            if not subschema.get('omitWhenMerged'):
                yield from changes(child, subschema, p, release_id)
    elif isinstance(value, list):
        elements = resolve(schema['items'])
        if schema.get('wholeListMerge') or 'id' not in elements.get('properties', {}):
            check_literal(value, schema, path)
            yield path, value
            return
        seen = set()
        for n, element in enumerate(value):
            if not isinstance(element, dict):
                raise ValueError(f'{pointer(path)}/{n} must be an object')
            identity = element.get('id')
            if identity is None:
                if 'id' in elements.get('required', []):
                    raise ValueError(f'{pointer(path)}/{n} missing required identifier')
                # Optional anonymous items append once per release, matching the reference behavior.
                selector = '@anon:' + encode([release_id, n])
            elif type(identity) in (str, int):
                selector = ('@s:' if isinstance(identity, str) else '@i:') + str(identity)
            else:
                raise ValueError(f'{pointer(path)}/{n} invalid identifier')
            if selector in seen:
                raise ValueError(f'duplicate identifier at {pointer(path + (Item(selector),))}')
            seen.add(selector)
            yield from changes(element, elements, path + (Item(selector),), release_id)
    else:
        yield path, value


def materialize(value):
    if not isinstance(value, dict):
        return value
    if value and isinstance(next(iter(value)), Item):
        return [materialize(v) for v in value.values()]
    return {k: materialize(v) for k, v in value.items()}


def removed(value, path):
    """Emit leaf-level evidence of a subtree deletion for exact field queries."""
    if isinstance(value, dict) and value:
        for key, child in value.items():
            yield from removed(child, path + (key,))
    else:
        yield path, materialize(value)


def apply(state, path, value):
    node = state
    for key in path[:-1]:
        if value is None and key not in node:
            return
        node = node.setdefault(key, {})
    key = path[-1]
    old = node.get(key, MISSING)
    if value is None:
        if old is not MISSING:
            del node[key]
            for removed_path, previous in removed(old, path):
                yield removed_path, 'remove', previous, None
            if isinstance(old, dict) and old:
                yield path, 'remove', materialize(old), None
    elif old is MISSING or not same(old, value):
        node[key] = value
        yield path, 'add' if old is MISSING else 'replace', None if old is MISSING else materialize(old), value


@dataclass
class Release:
    data: dict
    file: str
    index: int
    uri: str
    time: tuple

    @property
    def location(self):
        return f'{self.file}#/releases/{self.index}'


def load_packages(files, ocid, cutoff):
    releases = {}
    notes = []
    for file in sorted(map(str, files)):
        try:
            with open(file, encoding='utf-8-sig') as f:
                pkg = read(f)
            if not isinstance(pkg, dict) or pkg.get('version') != '1.1' or not isinstance(pkg.get('releases'), list):
                raise ValueError('expected an OCDS 1.1 release package containing a releases array')
            if pkg.get('extensions'):
                raise ValueError(f'unsupported declared extensions {encode(pkg["extensions"])}')
            for i, data in enumerate(pkg['releases']):
                if not isinstance(data, dict) or not isinstance(data.get('ocid'), str):
                    raise ValueError(f'releases/{i} needs an ocid')
                if data['ocid'] != ocid:
                    continue
                when = instant(data.get('date'))
                if cutoff is not None and when > cutoff:
                    continue
                rid = data.get('id')
                tags = data.get('tag')
                if not isinstance(rid, str) or not rid or not isinstance(tags, list) or not tags or not all(isinstance(t, str) for t in tags):
                    raise ValueError(f'releases/{i} needs a release id and nonempty string tag array')
                if 'compiled' in tags:
                    raise ValueError(f'releases/{i} is already compiled; supply individual source releases')
                source = Release(data, file, i, pkg.get('uri', ''), when)
                if rid in releases:
                    old = releases[rid]
                    if not same(old.data, data):
                        raise ValueError(f'conflicting release id {rid!r} at {old.location} and {source.location}')
                    notes.append(f'identical duplicate {rid!r}: {source.location} (kept {old.location})')
                else:
                    releases[rid] = source
        except (ValueError, OSError) as exc:
            raise ValueError(f'{file}: {exc}') from exc
    if not releases:
        raise ValueError(f'no eligible releases for {ocid!r} at the requested cutoff')
    return sorted(releases.values(), key=lambda r: (r.time, r.data['id'])), notes


def competing_writes(patches):
    """Compare releases within one instant, including a parent's removal vs a child's write."""
    prior = {}
    descendants = {}
    for release, patch in patches:
        rid = release.data['id']
        for path, value in patch:
            for n in range(1, len(path) + 1):
                ancestor = path[:n]
                if ancestor in prior:
                    old, old_id = prior[ancestor]
                    if not same(old, value):
                        return pointer(path), old_id, rid
            if path in descendants and (value is not None or descendants[path][0] is not None):
                return pointer(path), descendants[path][1], rid
        for path, value in patch:
            prior[path] = value, rid
            for n in range(1, len(path)):
                # A non-null descendant is sufficient to conflict with a later parent removal.
                if path[:n] not in descendants or value is not None:
                    descendants[path[:n]] = value, rid
    return None


def timeline(releases, ties, notes, collect=True):
    """Yield each release, the live keyed state and that release's effective events."""
    state = {}
    for _, group in groupby(releases, key=lambda r: r.time):
        batch = list(group)
        patches = []
        for release in batch:
            try:
                patch = list(changes(release.data, SCHEMA, (), release.data['id']))
            except ValueError as exc:
                raise ValueError(f'{release.location} ({release.data["id"]}): {exc}') from exc
            patches.append((release, patch))
        if len(batch) > 1:
            conflict = competing_writes(patches)
            if conflict:
                p, a, b = conflict
                msg = f'same-instant conflict at {p} between {a!r} and {b!r}'
                if ties == 'reject':
                    raise ValueError(msg + '; use --ties id to choose release-ID order')
                notes.append(msg + '; using release-ID order')
            else:
                notes.append('same instant, compatible writes: ' + ', '.join(r.data['id'] for r in batch))
        for release, patch in patches:
            events = []
            for path, value in patch:
                for changed, operation, previous, new in apply(state, path, value):
                    if collect:
                        events.append(dict(path=pointer(changed), operation=operation, before=previous, after=new,
                                            release_id=release.data['id'], date=release.data['date'], tag=release.data['tag'],
                                            source=release.location, package_uri=release.uri))
            yield release, state, events


def replay(files, ocid, cutoff=None, ties='reject', collect=True):
    releases, notes = load_packages(files, ocid, cutoff)
    history = []
    for release, state, events in timeline(releases, ties, notes, collect):
        history.extend(events)
    compiled = materialize(state)
    last = releases[-1].data
    compiled.update(id=f'{ocid}-{last["date"]}', date=last['date'], tag=['compiled'])
    return compiled, history, notes
