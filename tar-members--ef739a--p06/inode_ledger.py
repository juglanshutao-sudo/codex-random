#!/usr/bin/env python3
"""Inspect uncompressed Linux newc/CRC initramfs members without extraction."""
import argparse
from collections import defaultdict
from contextlib import nullcontext
import hashlib
import json
import re
import stat
import sys

KINDS = {stat.S_IFREG: 'file', stat.S_IFDIR: 'directory', stat.S_IFLNK: 'symlink',
         stat.S_IFCHR: 'char', stat.S_IFBLK: 'block', stat.S_IFIFO: 'fifo', stat.S_IFSOCK: 'socket'}
EMPTY_HASH = hashlib.sha256(b'').hexdigest()
CHUNK = 128 * 1024


class InvalidArchive(ValueError):
    pass


class Reader:
    def __init__(self, file):
        self.file = file
        self.offset = 0

    def take(self, count, label):
        data = self.file.read(count)
        if len(data) != count:
            raise InvalidArchive(f'offset {self.offset + len(data)}: incomplete {label}')
        self.offset += count
        return data

    def next_header(self):
        while block := self.file.peek(8192):
            padding = len(block) - len(block.lstrip(b'\0'))
            if padding:
                self.take(padding, 'padding')
            if padding != len(block):
                if self.offset % 4:
                    raise InvalidArchive(f'offset {self.offset}: header is not aligned to four bytes')
                return True
        return False

    def entry(self, index):
        offset = self.offset
        header = self.take(110, 'newc header')
        magic = header[:6]
        if magic not in (b'070701', b'070702') or not re.fullmatch(b'[0-9a-fA-F]{104}', header[6:]):
            raise InvalidArchive(f'offset {offset}: expected an uncompressed newc/CRC header')
        fields = [int(header[i:i+8], 16) for i in range(6, 110, 8)]
        ino, mode, uid, gid, nlink, mtime, size, major, minor, rmajor, rminor, namesize, check = fields
        if not 1 <= namesize <= 4096:
            raise InvalidArchive(f'offset {offset}: invalid c_namesize {namesize}')
        raw_name = self.take(namesize, 'name')
        name, terminator, extra = raw_name.partition(b'\0')
        if not name or not terminator or extra.strip(b'\0'):
            raise InvalidArchive(f'offset {offset}: invalid terminated name')
        name = name.decode('utf-8', 'surrogateescape')
        if self.take(-self.offset % 4, 'name alignment').strip(b'\0'):
            raise InvalidArchive(f'offset {offset}: nonzero name alignment')
        if magic == b'070701' and check:
            raise InvalidArchive(f'offset {offset}: nonzero newc checksum field')
        if name == 'TRAILER!!!':
            if size or check:
                raise InvalidArchive(f'offset {offset}: invalid trailer payload or checksum')
            return None
        kind = KINDS.get(stat.S_IFMT(mode))
        if not kind or (size and kind not in ('file', 'symlink')):
            raise InvalidArchive(f'offset {offset}: invalid file type or data size')
        if kind == 'symlink' and not 0 < size <= 4096:
            raise InvalidArchive(f'offset {offset}: invalid symlink target size')
        digest = hashlib.sha256()
        checksum = 0
        target = b''
        remaining = size
        while remaining:
            part = self.take(min(CHUNK, remaining), 'payload')
            digest.update(part)
            if magic == b'070702':
                checksum = (checksum + sum(part)) & 0xffffffff
            if kind == 'symlink':
                target += part
            remaining -= len(part)
        if check != checksum:
            raise InvalidArchive(f'offset {offset}: CRC byte sum {checksum:#x} differs from {check:#x}')
        row = dict(index=index, offset=offset, name=name, kind=kind, mode=oct(mode & 0o7777),
                   uid=uid, gid=gid, mtime=mtime, inode=ino, device=[major, minor], nlink=nlink,
                   stored_size=size, logical_size=None, source=None, sha256=None)
        if kind in ('file', 'symlink'):
            row.update(logical_size=size, source=index, sha256=digest.hexdigest(), stored_sha256=digest.hexdigest())
        if kind == 'symlink':
            if b'\0' in target:
                raise InvalidArchive(f'offset {offset}: symlink target contains a NUL byte')
            row['target'] = target.decode('utf-8', 'surrogateescape')
        if kind in ('block', 'char'):
            row['rdev'] = [rmajor, rminor]
        return row


def resolve(segment, findings):
    groups = defaultdict(list)

    def flag(code, rows, detail):
        findings.append(dict(code=code, segment=segment['id'], members=[r['index'] for r in rows], detail=detail))

    for row in segment['members']:
        if row['nlink'] == 0:
            flag('zero-nlink', [row], 'member declares no links')
        if row['kind'] != 'directory' and row['nlink'] > 1:
            groups[(*row['device'], row['inode'])].append(row)
    for key, rows in groups.items():
        links = {r['nlink'] for r in rows}
        names = {r['name'] for r in rows}
        if len(links) != 1:
            flag('nlink-disagreement', rows, f'declared link counts {sorted(links)}')
        if len(names) < max(links):
            flag('partial-group', rows, f'{len(names)} distinct names, maximum declared count {max(links)}')
        if len(names) > min(links):
            flag('excess-names', rows, f'{len(names)} distinct names, minimum declared count {min(links)}')
        kinds = {r['kind'] for r in rows}
        if len(kinds) != 1:
            flag('type-conflict', rows, 'one device/inode tuple declares multiple file types')
        for kind in sorted(kinds):
            same_kind = [r for r in rows if r['kind'] == kind]
            if kind in ('block', 'char'):
                devices = {tuple(r['rdev']) for r in same_kind}
                if len(devices) > 1:
                    flag('rdev-conflict', same_kind, f'linked device numbers disagree: {sorted(devices)}')
            carriers = [r for r in same_kind if r['stored_size']]
            if len({r['stored_sha256'] for r in carriers}) > 1:
                flag('payload-replaced', carriers, 'later nonempty data replaces an earlier version')
            group = dict(device=list(key[:2]), inode=key[2], kind=kind, declared=sorted(links),
                         members=[r['index'] for r in same_kind], carriers=[r['index'] for r in carriers])
            segment['groups'].append(group)
            if kind not in ('file', 'symlink'):
                continue
            source = carriers[-1] if carriers else None
            complete = len(kinds) == len(links) == 1 and len(names) == max(links)
            for row in same_kind:
                row['source'] = source['index'] if source else None
                row['logical_size'] = source['stored_size'] if source else (0 if complete else None)
                row['sha256'] = source['stored_sha256'] if source else (EMPTY_HASH if complete else None)
                if kind == 'symlink' and source:
                    row['logical_target'] = source['target']


def iter_segments(file):
    """A trailer isolates inode identities, so only its segment needs buffering."""
    reader = Reader(file)
    number = 1
    members = []
    while reader.next_header():
        row = reader.entry(len(members) + 1)
        if row is not None:
            members.append(row)
            continue
        findings = []
        segment = dict(id=number, trailer=True, members=members, groups=[])
        resolve(segment, findings)
        yield segment, findings
        number += 1
        members = []
    if members:
        findings = []
        segment = dict(id=number, trailer=False, members=members, groups=[])
        resolve(segment, findings)
        yield segment, findings


def inspect(file):
    segments, findings = [], []
    for segment, issues in iter_segments(file):
        segments.append(segment)
        findings.extend(issues)
    return dict(schema='inode-ledger/v1', segments=segments, findings=findings)


def stream_manifest(file):
    count = issue_count = 0
    for segment, issues in iter_segments(file):
        print(json.dumps(dict(kind='segment', segment=segment, findings=issues)), flush=True)
        count += 1
        issue_count += len(issues)
    print(json.dumps(dict(kind='complete', segments=count, findings=issue_count)))
    return issue_count


def text_report(report):
    for segment in report['segments']:
        print(f"SEGMENT {segment['id']}  {len(segment['members'])} members  {len(segment['groups'])} link groups")
        print('  #  NAME  TYPE  STORED  LOGICAL  SOURCE  SHA-256')
        for row in segment['members']:
            logical = row['logical_size'] if row['logical_size'] is not None else '-'
            print(' ', row['index'], json.dumps(row['name']), row['kind'], row['stored_size'], logical,
                  row['source'] or '-', row['sha256'] or '-')
    for finding in report['findings']:
        print(f"FINDING {finding['code']}  segment {finding['segment']}  members {finding['members']}  {finding['detail']}")
    print(f"{len(report['segments'])} segments, {len(report['findings'])} findings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', help='uncompressed newc/CRC image or - for standard input')
    output = parser.add_mutually_exclusive_group()
    output.add_argument('--segments-jsonl', action='store_true', help='stream resolved segments and a final completion record')
    output.add_argument('--json', action='store_true', help='write the complete machine-readable manifest')
    parser.add_argument('--strict', action='store_true', help='exit 1 if the manifest contains audit findings')
    args = parser.parse_args()
    try:
        source = nullcontext(sys.stdin.buffer) if args.archive == '-' else open(args.archive, 'rb')
        with source as file:
            if args.segments_jsonl:
                findings = stream_manifest(file)
                return int(args.strict and bool(findings))
            report = inspect(file)
    except (OSError, InvalidArchive) as error:
        print(f'inode-ledger: {error}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=True))
    else:
        text_report(report)
    return int(args.strict and bool(report['findings']))


if __name__ == '__main__':
    raise SystemExit(main())
