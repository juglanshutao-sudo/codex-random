"""Compare closed Python generic-function registrations without importing a plugin."""
import abc
import argparse
from collections import deque
import functools
import json
import keyword
import os
from pathlib import Path
import platform
import re
import sys
from tempfile import NamedTemporaryFile


class ManifestError(ValueError):
    pass


def fields(value, required, optional, loc):
    if not isinstance(value, dict):
        raise ManifestError(f'{loc}: expected an object')
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise ManifestError(f'{loc}: missing {sorted(missing)}, unexpected {sorted(extra)}')


def string(value, loc):
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f'{loc}: expected a nonempty string')
    return value


def array(value, loc):
    if not isinstance(value, list):
        raise ManifestError(f'{loc}: expected an array')
    return value


def known(value, classes, loc):
    if not isinstance(value, str) or value not in classes:
        raise ManifestError(f'{loc}: unknown type {value!r}')
    return classes[value]


def read_json(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ManifestError(f'duplicate JSON field {key!r}')
            obj[key] = value
        return obj
    try:
        with open(path, encoding='utf-8') as data:
            return json.load(data, object_pairs_hook=unique)
    except (ValueError, OSError) as error:
        raise ManifestError(f'{path}: {error}') from error


def type_table(declarations):
    classes = {'object': object}
    edges = {'object': []}
    for i, entry in enumerate(array(declarations, 'types')):
        loc = f'types[{i}]'
        fields(entry, ['name'], ['bases', 'abc'], loc)
        name = string(entry['name'], loc + '.name')
        if not name.isidentifier() or keyword.iskeyword(name) or name in classes:
            raise ManifestError(f'{loc}.name: duplicate, reserved or invalid identifier {name!r}')
        base_names = array(entry.get('bases', []), loc + '.bases') or ['object']
        bases = tuple(known(n, classes, loc + '.bases') for n in base_names)
        abstract = entry.get('abc', False)
        if type(abstract) is not bool:
            raise ManifestError(f'{loc}.abc: expected boolean')
        meta = abc.ABCMeta if abstract else type
        try:
            classes[name] = meta(name, bases, {'__module__': 'manifest'})
        except TypeError as error:
            raise ManifestError(f'{loc}: {error}') from error
        edges[name] = [{'to': n, 'kind': 'base', 'at': loc} for n in base_names]
    return classes, edges


def bind_marker():
    def marker(_):
        return None
    return marker


def paths_from(name, edges):
    """One shortest proof of each reachable membership; immediate nominal edges first."""
    queue = deque([name])
    paths = {name: []}
    while queue:
        current = queue.popleft()
        for edge in edges[current]:
            other = edge['to']
            if other not in paths:
                paths[other] = paths[current] + [dict(edge, **{'from': current})]
                queue.append(other)
    return paths


def audit(manifest):
    fields(manifest, ['types', 'events', 'queries'], [], 'manifest')
    classes, edges = type_table(manifest['types'])
    generic = functools.singledispatch(bind_marker())
    history = {'object': [{'event': 0, 'key': 'object', 'impl': 'default', 'source': 'built-in'}]}
    keys_by_handler = {generic.dispatch(object): 'object'}
    virtual_events = []
    for idx, item in enumerate(array(manifest['events'], 'events')):
        loc = f'events[{idx}]'
        if not isinstance(item, dict) or 'kind' not in item:
            raise ManifestError(f'{loc}: missing event kind')
        if item['kind'] == 'virtual':
            fields(item, ['kind', 'class', 'abc', 'source'], [], loc)
            sub = known(item['class'], classes, loc + '.class')
            parent = known(item['abc'], classes, loc + '.abc')
            source = string(item['source'], loc + '.source')
            if not isinstance(parent, abc.ABCMeta):
                raise ManifestError(f'{loc}.abc: {parent.__name__} is not an ABC')
            redundant = issubclass(sub, parent)
            try:
                parent.register(sub)
            except RuntimeError as error:
                raise ManifestError(f'{loc}: {error}') from error
            virtual_events.append(dict(item, event=idx + 1, already_member=redundant))
            if not redundant:
                edges[sub.__name__].append({'to': parent.__name__, 'kind': 'virtual',
                                            'at': loc, 'source': source})
        elif item['kind'] == 'register':
            fields(item, ['kind', 'key', 'impl', 'source'], [], loc)
            key = item['key']
            cls = known(key, classes, loc + '.key')
            impl = string(item['impl'], loc + '.impl')
            source = string(item['source'], loc + '.source')
            fn = bind_marker()
            generic.register(cls, fn)
            keys_by_handler[fn] = key
            history.setdefault(key, []).append(dict(event=idx+1, key=key, impl=impl, source=source))
        else:
            raise ManifestError(f'{loc}.kind: unknown event {item["kind"]!r}')

    queries = {}
    for i, name in enumerate(array(manifest['queries'], 'queries')):
        cls = known(name, classes, f'queries[{i}]')
        if name in queries:
            raise ManifestError(f'queries[{i}]: duplicate type {name!r}')
        paths = paths_from(name, edges)
        candidates = {k: {'via': paths[k], 'registration': items[-1]}
                      for k, items in sorted(history.items()) if issubclass(cls, classes[k])}
        try:
            winner = keys_by_handler[generic.dispatch(cls)]
            record = history[winner][-1]
            state = 'default' if winner == 'object' else 'selected'
            outcome = dict(status=state, key=winner, impl=record['impl'], source=record['source'])
        except RuntimeError as error:
            if str(error) == "Inconsistent hierarchy":
                outcome = {"status":"inconsistent_hierarchy","candidates":sorted(candidates)}
            else:
                if not str(error).startswith("Ambiguous dispatch:"):
                    raise
                names = sorted(re.findall(r"<class 'manifest\.([^']+)'>",str(error)))
                if len(names) != 2 or any(n not in candidates for n in names):
                    raise ManifestError(f"unrecognized runtime ambiguity format: {error}") from error
                outcome = {"status":"ambiguous","keys":names}
        queries[name] = {'outcome': outcome, 'mro': [c.__name__ for c in cls.__mro__],
                         'candidates': candidates}
    return {'queries': queries, 'history': history, 'virtual': virtual_events}


def compare(old, new):
    changes = []
    for name in sorted(old['queries'].keys() | new['queries'].keys()):
        a, b = old['queries'].get(name), new['queries'].get(name)
        if a is None:
            change = 'added'
        elif b is None:
            change = 'removed'
        elif a['outcome'] != b['outcome']:
            change = 'changed'
        else:
            change = 'same'
        changes.append({'type': name, 'change': change,
                        'before': a and a['outcome'], 'after': b and b['outcome']})
    return {'format': 'dispatch-ledger/1', 'runtime': platform.python_implementation() + ' ' +
            platform.python_version(), 'changes': changes, 'before': old, 'after': new}


def render(report):
    if not isinstance(report, dict) or report.get('format') != 'dispatch-ledger/1':
        raise ManifestError('expected a dispatch-ledger/1 report')
    def label(x):
        if x is None:
            return '—'
        if x['status'] == 'inconsistent_hierarchy':
            return 'INCONSISTENT(' + ', '.join(x['candidates']) + ')'
        if x['status'] == 'ambiguous':
            return 'AMBIGUOUS(' + ', '.join(x['keys']) + ')'
        return f'{x["key"]} → {x["impl"]} [{x["source"]}]'
    try:
        lines = [report['runtime'], 'CHANGE    TYPE   BEFORE   →   AFTER']
        for row in report['changes']:
            lines.append(f'{row["change"]:8}  {row["type"]}   {label(row["before"])}   →   {label(row["after"])}')
        return '\n'.join(lines)
    except (KeyError, TypeError, ValueError) as error:
        raise ManifestError('incomplete report') from error


def explain(report, name):
    render(report)
    if not any(row['type'] == name for row in report['changes']):
        raise ManifestError(f'{name}: not queried in either manifest')
    lines = [name]
    try:
        for version in ('before', 'after'):
            snapshot = report[version]
            query = snapshot['queries'].get(name)
            lines.append(f'[{version}]')
            if query is None:
                lines.append('not queried')
                continue
            lines.append('nominal MRO: ' + ' → '.join(query['mro']))
            lines.append('dispatch: ' + json.dumps(query['outcome'], ensure_ascii=False))
            for key, candidate in query['candidates'].items():
                chain = [name]
                for edge in candidate['via']:
                    origin = edge.get('source', 'declaration')
                    chain.append(f'--{edge["kind"]} {edge["at"]} ({origin})--> {edge["to"]}')
                lines.append(f'  {key}: ' + ' '.join(chain))
                for r in snapshot['history'][key]:
                    lines.append(f'    #{r["event"]} {r["impl"]} [{r["source"]}]')
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ManifestError('incomplete report') from error
    return '\n'.join(lines)


def save_report(path, payload):
    dest = Path(path)
    output = NamedTemporaryFile('w', encoding='utf-8', dir=dest.parent, delete=False)
    temp_path = Path(output.name)
    try:
        with output:
            json.dump(payload, output, indent=2, ensure_ascii=False)
            output.write('\n')
        os.replace(temp_path, dest)
    finally:
        temp_path.unlink(missing_ok=True)


def query_history(manifest, query):
    """Replay declaration prefixes in isolated type universes to locate changes."""
    actions = manifest["events"]
    states = []
    for n in range(len(actions)+1):
        version = dict(manifest,events=actions[:n],queries=[query])
        current = audit(version)["queries"][query]["outcome"]
        if not states or current != states[-1]["outcome"]:
            states.append(dict(event_index=n,trigger=actions[n-1] if n else None,outcome=current))
    return dict(query=query,events_examined=len(actions),changes=states)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    diff = commands.add_parser('diff', help='compare two manifests')
    diff.add_argument('before')
    diff.add_argument('after')
    diff.add_argument('-o', '--output', help='save full JSON evidence')
    view = commands.add_parser('show', help='read a saved report')
    view.add_argument('report')
    view.add_argument('--type', dest='query_type', help='show membership and registration history')
    trace = commands.add_parser("trace",help="locate registration events that changed one dispatch result")
    trace.add_argument("manifest")
    trace.add_argument("query")
    args = parser.parse_args()
    try:
        if args.action == "trace":
            manifest=read_json(args.manifest)
            audit(manifest)
            print(json.dumps(query_history(manifest,args.query),ensure_ascii=False,indent=2))
            return
        if args.action == 'diff':
            if args.output and Path(args.output).resolve() in {Path(args.before).resolve(), Path(args.after).resolve()}:
                raise ManifestError('output must be separate from the input manifests')
            try:
                before = audit_with_file(args.before)
                after = audit_with_file(args.after)
                report = compare(before, after)
            except RecursionError as error:
                raise ManifestError('type hierarchy exceeds runtime recursion capacity') from error
            if args.output:
                save_report(args.output, report)
        else:
            report = read_json(args.report)
        if args.action == 'show' and args.query_type:
            print(explain(report, args.query_type))
        else:
            print(render(report))
    except (ManifestError, OSError) as error:
        parser.exit(2, f'error: {error}\n')


def audit_with_file(path):
    # Validate independently so every malformed manifest error names its file.
    data = read_json(path)
    try:
        result = audit(data)
    except ManifestError as error:
        raise ManifestError(f'{path}: {error}') from error
    return result


if __name__ == '__main__':
    main()
