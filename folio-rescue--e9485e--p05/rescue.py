#!/usr/bin/env python3
"""Recover a local OCFL object version to a fixity-checked BagIt package."""
import argparse
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
from tempfile import TemporaryDirectory

BUFFER = 1024 * 1024


class Invalid(ValueError):
    """The input or requested destination cannot be used safely."""


def require(condition, message):
    if not condition:
        raise Invalid(message)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate JSON key {key!r}')
        result[key] = value
    return result


def parts(path):
    require(isinstance(path, str), 'path must be text')
    path.encode('utf-8')
    require('\x00' not in path and not any(x in ('', '.', '..') for x in path.split('/')),
            f'invalid relative path {path!r}')
    return path.split('/')


def regular(root, relative):
    p = root
    for element in parts(relative):
        p = p / element
        mode = p.lstat().st_mode
        if stat.S_ISLNK(mode):
            raise OSError(errno.ELOOP, 'symbolic link', relative)
    if not stat.S_ISREG(mode):
        raise OSError(errno.EINVAL, 'not a regular file', relative)
    return p


def path_index(mapping, length, label):
    require(isinstance(mapping, dict), f'invalid {label} mapping')
    names = set()
    digests = set()
    for digest, paths in mapping.items():
        require(re.fullmatch(f'[0-9a-fA-F]{{{length}}}', digest), f'invalid digest in {label}')
        require(digest.lower() not in digests, f'repeated digest in {label}')
        digests.add(digest.lower())
        require(isinstance(paths, list) and paths, f'empty or missing paths in {label}')
        for name in paths:
            parts(name)
            require(name not in names, f'duplicate {label} path {name!r}')
            names.add(name)
    for name in names:
        segments = name.split('/')
        for end in range(1, len(segments)):
            require('/'.join(segments[:end]) not in names, f'file/directory conflict in {label}: {name!r}')
    return names


def load(root):
    raw = regular(root, 'inventory.json').read_bytes()
    inv = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_keys)
    require(isinstance(inv, dict), 'inventory must be a JSON object')
    algo = inv.get('digestAlgorithm')
    require(algo in ('sha256', 'sha512'), 'expected sha256 or sha512 inventory')
    inventory_digest = hashlib.new(algo, raw).hexdigest()
    sidecar = regular(root, f'inventory.json.{algo}').read_text(encoding='ascii')
    match = re.fullmatch(r'([0-9a-fA-F]+)[ \t]+inventory\.json\n?', sidecar)
    require(match and match[1].lower() == inventory_digest, 'inventory sidecar mismatch')
    fmt = {'https://ocfl.io/1.0/spec/#inventory':'1.0',
           'https://ocfl.io/1.1/spec/#inventory':'1.1'}.get(inv.get('type'))
    require(fmt, 'supported inventory types are OCFL 1.0 and 1.1')
    marker = 'ocfl_object_' + fmt
    require(regular(root, '0='+marker).read_bytes() == (marker+'\n').encode(),
            'object declaration differs from inventory type')
    require(isinstance(inv.get('id'), str) and inv['id'], 'missing object identifier')
    length = len(inventory_digest)
    manifest = inv.get('manifest')
    physical = path_index(manifest, length, 'manifest')
    versions = inv.get('versions')
    require(isinstance(versions, dict) and versions, 'missing versions')
    require(all(re.fullmatch(r'v[0-9]+', key) for key in versions), 'invalid version key')
    keys = sorted(versions, key=lambda k: int(k[1:]))
    width = len(keys[0])-1
    require(all(k == 'v'+str(n).zfill(width) for n,k in enumerate(keys, 1)),
            'version sequence is incomplete or inconsistently padded')
    require(inv.get('head') == keys[-1], 'head must identify latest version')
    content = inv.get('contentDirectory', 'content')
    require(len(parts(content)) == 1, 'invalid contentDirectory')
    for path in physical:
        segs = parts(path)
        require(len(segs) >= 3 and segs[0] in versions and segs[1] == content,
                f'path outside object content directory: {path!r}')
    for version in versions.values():
        require(isinstance(version, dict), 'invalid version record')
        state = version.get('state')
        path_index(state, length, 'state')
        require(all(d in manifest for d in state), 'state digest missing from manifest (including case)')
    return inv, inventory_digest, keys


def inspect_content(root, relative, algo, writer):
    """Only source I/O errors can select a fallback; write errors abort the export."""
    try:
        reader = regular(root, relative).open('rb')
    except OSError as exc:
        return {'status':'source_error', 'reason':exc.strerror}
    source_hash = hashlib.new(algo)
    transfer_hash = hashlib.sha256()
    size = 0
    with reader:
        while True:
            try:
                block = reader.read(BUFFER)
            except OSError as exc:
                return {'status':'source_error', 'reason':exc.strerror}
            if not block:
                break
            source_hash.update(block)
            transfer_hash.update(block)
            size += len(block)
            if writer:
                writer.write(block)
    return {'digest':source_hash.hexdigest(), 'sha256':transfer_hash.hexdigest(), 'bytes':size}


def recover(root, inv, version, inventory_hash, stage=None, *, all_copies=False):
    algo = inv['digestAlgorithm']
    receipt = {'object_id':inv['id'], 'version':version, 'inventory_algorithm':algo,
               'inventory_digest':inventory_hash, 'status':'recoverable', 'content':[],
               'unrecoverable':[], 'file_count':0, 'byte_count':0}
    for digest, logical in sorted(inv['versions'][version]['state'].items()):
        names = sorted(logical)
        row = {'expected_digest':digest, 'logical_paths':names, 'attempts':[], 'source':None}
        receipt['content'].append(row)
        scratch = stage / '.content' if stage else None
        for source in sorted(inv['manifest'][digest]):
            if scratch:
                with scratch.open('wb') as writer:
                    result = inspect_content(root, source, algo, writer)
            else:
                result = inspect_content(root, source, algo, None)
            attempt = {'path':source}
            row['attempts'].append(attempt)
            if 'digest' not in result:
                attempt.update(result)
                continue
            if result['digest'] != digest.lower():
                attempt.update(status='digest_mismatch', observed_digest=result['digest'])
                continue
            attempt['status'] = 'verified'
            if row['source'] is not None:
                continue
            row.update(source=source, bytes=result['bytes'], sha256=result['sha256'])
            receipt['file_count'] += len(names)
            receipt['byte_count'] += result['bytes'] * len(names)
            if stage:
                primary = stage / 'data' / names[0]
                primary.parent.mkdir(parents=True, exist_ok=True)
                scratch.rename(primary)
                for name in names[1:]:
                    path = stage / 'data' / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(primary, path)
            if not all_copies:
                break
        if row['source'] is None:
            receipt['status'] = 'incomplete'
            receipt['unrecoverable'].extend(names)
    receipt['unrecoverable'].sort()
    if all_copies:
        attempts = [attempt for row in receipt['content'] for attempt in row['attempts']]
        failed = [a['path'] for a in attempts if a['status'] != 'verified']
        receipt['replica_audit'] = {'checked': len(attempts), 'verified': len(attempts) - len(failed),
                                    'failed_sources': sorted(failed)}
    return receipt


def bag_path(name):
    return name.replace('%','%25').replace('\r','%0D').replace('\n','%0A')


def write_tags(stage, report):
    (stage/'bagit.txt').write_text('BagIt-Version: 1.0\nTag-File-Character-Encoding: UTF-8\n',
                                    encoding='utf-8')
    (stage/'bag-info.txt').write_text(f"Payload-Oxum: {report['byte_count']}.{report['file_count']}\n",
                                      encoding='utf-8')
    (stage/'recovery.json').write_text(json.dumps(report, ensure_ascii=True, indent=2)+'\n',
                                       encoding='utf-8')
    entries = sorted((name, row['sha256']) for row in report['content'] for name in row['logical_paths'])
    with (stage/'manifest-sha256.txt').open('w', encoding='utf-8') as stream:
        for name, digest in entries:
            stream.write(f'{digest}  data/{bag_path(name)}\n')
    tags = sorted(f for f in stage.iterdir() if f.is_file())
    with (stage/'tagmanifest-sha256.txt').open('w', encoding='utf-8') as stream:
        for path in tags:
            with path.open('rb') as f:
                digest = hashlib.file_digest(f, 'sha256').hexdigest()
            stream.write(f'{digest}  {path.name}\n')


def publish(stage, target):
    # Atomically refuse any existing destination, including an empty directory.
    libc = ctypes.CDLL(None, use_errno=True)
    require(hasattr(libc, 'renameat2'), 'publishing requires Linux renameat2')
    if libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(target), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(target))


def run(args):
    root = args.object.resolve(strict=True)
    inv, inv_hash, keys = load(root)
    if args.command == 'versions':
        rows = [{'version':k, 'created':inv['versions'][k].get('created'),
                 'message':inv['versions'][k].get('message'),
                 'files':sum(map(len,inv['versions'][k]['state'].values()))} for k in keys]
        return {'object_id':inv['id'], 'head':inv['head'], 'versions':rows}
    version = inv['head'] if args.version == 'head' else args.version
    require(version in inv['versions'], f'unknown version {version!r}; choose from {", ".join(keys)}')
    if args.command == 'check':
        return recover(root, inv, version, inv_hash, all_copies=args.all_copies)
    dest = args.destination
    require(not os.path.lexists(dest), f'destination already exists: {dest}')
    target = dest.parent.resolve(strict=True) / dest.name
    require(not target.is_relative_to(root), 'destination must be outside the source object')
    with TemporaryDirectory(prefix='.folio-rescue-', dir=target.parent) as temporary:
        stage = Path(temporary) / 'bag'
        (stage/'data').mkdir(parents=True)
        receipt = recover(root, inv, version, inv_hash, stage)
        if receipt['status'] == 'recoverable':
            write_tags(stage, receipt)
            publish(stage, target)
            return {'status':'published', 'version':version, 'destination':str(target),
                    'files':receipt['file_count'], 'bytes':receipt['byte_count']}
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    for name, desc in [('versions','list available logical versions'), ('check','verify available source bytes'),
                       ('restore','verify source bytes and publish a new BagIt directory')]:
        sub = subs.add_parser(name, help=desc)
        sub.add_argument('object', type=Path, help='read-only OCFL object directory')
        if name == 'check':
            sub.add_argument('--all-copies', action='store_true', help='check every inventoried copy for the requested version')
        if name == 'restore':
            sub.add_argument('destination', type=Path, help='new directory in an existing parent')
        if name != 'versions':
            sub.add_argument('--version', default='head', help='inventory version key, or head (default)')
    args = parser.parse_args()
    try:
        report = run(args)
        code = int(report.get('status') == 'incomplete')
    except (OSError, ValueError, TypeError, OverflowError, RecursionError) as exc:
        report = {'status':'error','message':str(exc)}
        code = 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
