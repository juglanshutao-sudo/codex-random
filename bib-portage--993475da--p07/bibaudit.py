"""Verify or reconstruct a Bib Portage schema-1 bundle from relocated source files."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

from bibscan import FormatError, Scanner


def is_digest(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def load_manifest(path):
    manifest = json.loads(path.read_bytes())
    if not isinstance(manifest, dict) or type(manifest.get('schema')) is not int or manifest['schema'] != 1:
        raise ValueError('expected a Bib Portage schema-1 manifest')
    dbs = manifest.get('databases')
    if (not isinstance(dbs, list) or not dbs or not all(isinstance(s, str) and s for s in dbs)
            or len(set(dbs)) != len(dbs)):
        raise ValueError('expected an ordered list of unique database paths')
    records = manifest.get('records')
    if not isinstance(records, list) or not is_digest(manifest.get('output_sha256')):
        raise ValueError('invalid record list or output SHA-256')
    spans = defaultdict(list)
    for i, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f'record {i}: expected an object')
        bounds = item.get('bytes')
        source = item.get('source')
        if (not isinstance(bounds, list) or len(bounds) != 2 or not all(type(v) is int for v in bounds)
                or not 0 <= bounds[0] < bounds[1] or source not in dbs
                or not isinstance(item.get('kind'), str) or not isinstance(item.get('key'), str)
                or not is_digest(item.get('sha256'))):
            raise ValueError(f'record {i}: invalid source, interval, identity or SHA-256')
        spans[source].append(bounds)
    for source, intervals in spans.items():
        intervals.sort()
        if any(a[1] > b[0] for a, b in zip(intervals, intervals[1:])):
            raise ValueError(f'overlapping source intervals in {source}')
    return manifest


def locate(source_root, declared, overrides, issues):
    if overrides is not None:
        if len(declared) != len(overrides):
            issues.append({'code': 'source_count', 'expected': len(declared), 'actual': len(overrides)})
            return {}
        return dict(zip(declared, overrides))
    paths = {}
    for name in declared:
        try:
            root = source_root.resolve()
            candidate = (root/name).resolve()
        except (OSError, ValueError, RuntimeError) as error:
            issues.append({'code': 'source_path', 'source': name, 'detail': str(error)})
            continue
        if Path(name).is_absolute() or not candidate.is_relative_to(root):
            issues.append({'code': 'source_path', 'source': name,
                           'detail': 'Supply --bib with paths in original database order.'})
        else:
            paths[name] = candidate
    return paths


def recover_source(path, items, pieces, report):
    """Resolve original intervals first; shifted records require a unique identity and hash."""
    original = items[0][1]['source']
    try:
        requested = {(item['kind'], item['key']) for _, item in items}
        identities = set()
        by_digest = defaultdict(list)
        for record in Scanner(path).records():
            identity = (record.kind, record.name)
            if identity in requested:
                identities.add(identity)
                by_digest[(*identity, sha256(record.raw).hexdigest())].append(record)
    except (OSError, UnicodeError, FormatError) as error:
        report['issues'].append({'code': 'source_unavailable', 'source': original, 'detail': str(error)})
        return
    consumed = set()
    for index, item in items:
        identity = (item['kind'], item['key'])
        details = {'source': original, 'key': item['key'], 'kind': item['kind'],
                   'recorded_bytes': item['bytes']}
        matches = by_digest[(*identity, item['sha256'])]
        match = next((r for r in matches if [r.start, r.end] == item['bytes']), None)
        if match is None and len(matches) == 1:
            match = matches[0]
        if match is None or match.start in consumed:
            if matches:
                code = 'ambiguous_record'
            else:
                code = 'record_changed' if identity in identities else 'record_missing'
            report['issues'].append({'code': code, **details})
            continue
        consumed.add(match.start)
        if [match.start, match.end] != item['bytes']:
            report['relocated'].append({**details, 'current_bytes': [match.start, match.end]})
        pieces[index] = match.raw
        report['verified_records'] += 1


def publish(data, destination):
    # Link a complete sibling file. A concurrent creator keeps its output intact.
    stage = tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.bib-restore-', delete=False)
    temp = Path(stage.name)
    try:
        with stage:
            stage.write(data)
        os.link(temp, destination)
    finally:
        temp.unlink(missing_ok=True)


def audit(mode, args):
    report = {'operation': mode, 'verified_records': 0, 'relocated': [], 'issues': []}
    issues = report['issues']
    try:
        manifest = load_manifest(args.bundle/'sources.json')
    except (OSError, ValueError) as error:
        issues.append({'code': 'invalid_manifest', 'detail': str(error)})
        return report
    expected = manifest['output_sha256']
    report['expected_sha256'] = expected
    if mode == 'verify':
        try:
            actual = sha256((args.bundle/'references.bib').read_bytes()).hexdigest()
            report['output_sha256'] = actual
            if actual != expected:
                issues.append({'code': 'output_changed', 'actual': actual, 'expected': expected})
        except FileNotFoundError:
            issues.append({'code': 'output_missing'})
        except OSError as error:
            issues.append({'code': 'output_unreadable', 'detail': str(error)})
    paths = locate(args.source_root, manifest['databases'], args.bib, issues)
    grouped = defaultdict(list)
    pieces = [None] * len(manifest['records'])
    for i, item in enumerate(manifest['records']):
        grouped[item['source']].append((i, item))
    for source, items in grouped.items():
        if source in paths:
            recover_source(paths[source], items, pieces, report)
    if report['verified_records'] == len(pieces):
        payload = b'\n\n'.join(pieces) + (b'\n' if pieces else b'')
        recomposed = sha256(payload).hexdigest()
        report['recomposed_sha256'] = recomposed
        if recomposed != expected:
            issues.append({'code': 'recomposition_mismatch', 'actual': recomposed, 'expected': expected})
        if mode == 'restore' and not issues:
            try:
                publish(payload, args.destination)
                report['restored'] = str(args.destination)
            except FileExistsError:
                issues.append({'code': 'destination_exists', 'destination': str(args.destination)})
            except OSError as error:
                issues.append({'code': 'destination_unavailable', 'detail': str(error)})
    return report


def main(mode, argv):
    cli = argparse.ArgumentParser(prog=f'bibportage.py {mode}', description=__doc__)
    cli.add_argument('bundle', type=Path, help='directory with sources.json')
    if mode == 'restore':
        cli.add_argument('destination', type=Path, help='new output .bib file')
    group = cli.add_mutually_exclusive_group()
    group.add_argument('--source-root', type=Path, default=Path.cwd(), help='root for original relative source paths')
    group.add_argument('--bib', type=Path, nargs='+', help='relocated files, in manifest database order')
    report = audit(mode, cli.parse_args(argv))
    report['ok'] = not report['issues']
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['ok'] else 2
