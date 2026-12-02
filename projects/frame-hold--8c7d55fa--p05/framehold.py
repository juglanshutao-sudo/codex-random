#!/usr/bin/env python3
"""FrameHold – index, plan and deliver a numbered review sequence."""
import argparse
import ctypes
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
from collections import Counter


class Problem(ValueError):
    """Actionable input, integrity or delivery error."""


def need(condition, message):
    if not condition:
        raise Problem(message)


@dataclass(frozen=True)
class Sequence:
    pattern: str
    first: int
    last: int

    def __post_init__(self):
        need(isinstance(self.pattern, str) and self.pattern.isprintable(),
             '模式必须是可打印的文件名')
        need(len(self.pattern) <= 255 and not any(c in self.pattern for c in '/\\'),
             '模式必须是单一文件名，请用单独的目录参数')
        match = re.fullmatch(r'([^%]*)%0([1-9]|1[0-2])d([^%]*)', self.pattern)
        need(match, '需要一个固定宽度占位符，例如 shot.%04d.png（1 至 12 位）')
        width = int(match[2])
        need(type(self.first) is int and type(self.last) is int and
             0 <= self.first <= self.last < 10**width, '起止帧必须在补零宽度内且依次递增')
        need(self.last - self.first < 200_000, '一次最多处理 200000 个时间位置，请分段交接')
        object.__setattr__(self, 'matcher', re.compile(
            re.escape(match[1]) + '([0-9]+)' + re.escape(match[3])))

    def filename(self, number):
        return self.pattern % number

    def numbers(self):
        return range(self.first, self.last + 1)


def sequence_args(pattern, span):
    match = re.fullmatch(r'([0-9]{1,12}):([0-9]{1,12})', span)
    need(match, '范围格式为 START:END，例如 1001:1004')
    return Sequence(pattern, int(match[1]), int(match[2]))


def signature(s):
    return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def scan(src, seq):
    """Read only directory metadata. Include width aliases for the requested interval."""
    files, issues = {}, []
    for item in src.iterdir():
        match = seq.matcher.fullmatch(item.name)
        if not match:
            continue
        frame = int(match[1])
        if not seq.first <= frame <= seq.last:
            continue
        if item.name != seq.filename(frame):
            issues.append(f'{item.name} 补零宽度与模式不符')
            continue
        info = item.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            issues.append(f'{item.name} 需要非空的普通文件，请检查渲染占位或符号链接')
        else:
            files[frame] = signature(info)
    return files, sorted(issues)


def intervals(numbers):
    runs = []
    for n in numbers:
        if runs and runs[-1][1] == n-1:
            runs[-1][1] = n
        else:
            runs.append([n, n])
    return runs


def audit(seq, files, issues):
    return {'pattern': seq.pattern, 'range': [seq.first, seq.last], 'present': len(files),
            'missing': intervals(n for n in seq.numbers() if n not in files), 'issues': issues}


def digest_file(path, expected_stat=None, dest=None):
    """Hash the bytes actually read, optionally teeing into a new output file."""
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    digest = hashlib.sha256()
    with os.fdopen(os.open(path, flags), 'rb') as src:
        info = os.fstat(src.fileno())
        need(stat.S_ISREG(info.st_mode) and info.st_size > 0 and not path.is_symlink(),
             f'{path.name} 需要非空普通文件')
        before = signature(info)
        need(expected_stat is None or before == expected_stat, f'{path.name} 已变化，请重做计划')
        while chunk := src.read(1024 * 1024):
            digest.update(chunk)
            if dest is not None:
                dest.write(chunk)
        need(before == signature(os.fstat(src.fileno())), f'{path.name} 读取期间变化')
    return digest.hexdigest()


def parse_maps(items):
    result = {}
    for item in items:
        match = re.fullmatch(r'([0-9]{1,12})=([0-9]{1,12})', item)
        need(match, '--map 格式为 缺帧号=实际供帧号')
        frame, donor = int(match[1]), int(match[2])
        need(frame not in result, f'帧 {frame} 重复指定供图')
        result[frame] = donor
    return result


def clean_scan(src, seq):
    files, issues = scan(src, seq)
    need(not issues, '\n'.join(issues))
    return files


def build_plan(seq, sources, hold, remaps):
    for frame, donor in remaps.items():
        need(frame in seq.numbers() and frame not in sources, f'帧 {frame} 必须是范围内的缺帧')
        need(donor in sources, f'供帧 {donor} 必须是范围内的实际原图')
    rows = []
    previous = None
    for frame in seq.numbers():
        if frame in sources:
            op, donor = 'copy', frame
            previous = frame
        elif frame in remaps:
            op, donor = 'remap', remaps[frame]
        elif hold and previous is not None:
            op, donor = 'hold', previous
        else:
            raise Problem(f'帧 {frame} 缺少供图。用 --map {frame}=供帧号 指定；有前帧时也可用 --hold')
        rows.append({'frame': frame, 'operation': op, 'source': donor})
    return {'format': 'framehold/1', 'pattern': seq.pattern, 'range': [seq.first, seq.last],
            'hold': hold, 'remaps': {str(k): v for k, v in sorted(remaps.items())},
            'sources': {str(k): v for k, v in sorted(sources.items())}, 'frames': rows}


def check_manifest(data):
    need(isinstance(data, dict) and data.get('format') == 'framehold/1', '交接单格式无效')
    span = data.get('range')
    need(isinstance(span, list) and len(span) == 2, '交接单范围格式无效')
    seq = Sequence(data.get('pattern'), *span)
    hold = data.get('hold')
    need(type(hold) is bool, 'hold 必须为布尔值')
    sources, remaps = {}, {}
    for label, decoded in [('sources', sources), ('remaps', remaps)]:
        values = data.get(label)
        need(isinstance(values, dict), f'交接单缺少 {label}')
        for key, value in values.items():
            need(re.fullmatch(r'0|[1-9][0-9]{0,11}', key), f'{label} 帧号无效')
            n = int(key)
            need(n in seq.numbers(), f'{label} 帧号超出计划范围')
            if label == 'sources':
                need(isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value),
                     '源图摘要无效')
            else:
                need(type(value) is int, '供帧号必须为整数')
            decoded[n] = value
    expected = build_plan(seq, sources, hold, remaps)
    # Serialized comparison also distinguishes booleans from integers.
    need(json.dumps(data, sort_keys=True) == json.dumps(expected, sort_keys=True),
         '逐帧计划与策略或来源表不一致，请重新生成')
    return seq, sources


def read_manifest(path):
    def unique(pairs):
        entries = dict(pairs)
        need(len(entries) == len(pairs), '交接单包含重复字段')
        return entries
    with path.open(encoding='utf-8') as handle:
        data = json.load(handle, object_pairs_hook=unique)
    seq, hashes = check_manifest(data)
    return data, seq, hashes


def outside(src, target):
    parent = target.parent.resolve(strict=True)
    path = parent / target.name
    need(path != src and src not in path.parents, '输出必须放在源目录之外')
    need(not os.path.lexists(path), f'目标已存在，选择新路径：{path}')
    return path


def write_json(path, value):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write('\n')


def publish_dir(stage, dest):
    """Atomic directory publication with exclusive destination, even for racing writers."""
    if sys.platform == 'win32':
        os.rename(stage, dest)  # Windows rename fails if destination exists.
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        rc = libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(dest), 1)
    elif sys.platform == 'darwin' and hasattr(libc, 'renamex_np'):
        rc = libc.renamex_np(os.fsencode(stage), os.fsencode(dest), 4)
    else:
        raise Problem('系统缺少无覆盖目录发布操作，无法安全导出')
    if rc:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), dest.name)


def make_plan(src, seq, dest, hold, remaps):
    dest = outside(src, dest)
    files = clean_scan(src, seq)
    hashes = {n: digest_file(src / seq.filename(n), stamp) for n, stamp in files.items()}
    plan = build_plan(seq, hashes, hold, remaps)
    need(files == clean_scan(src, seq), '制订计划期间源目录发生变化')
    with tempfile.TemporaryDirectory(prefix='.framehold-', dir=dest.parent) as tmp:
        stage = Path(tmp) / 'plan.json'
        write_json(stage, plan)
        os.link(stage, dest)  # exclusive publication of finished file
    return plan


def apply_plan(path, src, dest):
    plan, seq, hashes = read_manifest(path)
    dest = outside(src, dest)
    files = clean_scan(src, seq)
    need(files.keys() == hashes.keys(), '源帧集合已变化，请重新审计及制订计划')
    with tempfile.TemporaryDirectory(prefix='.framehold-', dir=dest.parent) as tmp:
        stage = Path(tmp) / 'package'
        frames = stage / 'frames'
        frames.mkdir(parents=True)
        for n, expected in hashes.items():
            name = seq.filename(n)
            with (frames / name).open('xb') as handle:
                actual = digest_file(src / name, files[n], handle)
            need(actual == expected, f'{name} 与计划摘要不符，请重新制订计划')
        for row in plan['frames']:
            if row['operation'] != 'copy':
                staged_src = frames / seq.filename(row['source'])
                shutil.copyfile(staged_src, frames / seq.filename(row['frame']))
        need(files == clean_scan(src, seq), '导出期间源目录发生变化，请重新检查')
        write_json(stage / 'manifest.json', plan)
        publish_dir(stage, dest)
    return plan


def verify(package):
    plan, seq, hashes = read_manifest(package / 'manifest.json')
    folder = package / 'frames'
    need(not folder.is_symlink() and folder.is_dir(), '交付包缺少普通 frames 目录')
    expected = {seq.filename(n) for n in seq.numbers()}
    actual = {p.name for p in folder.iterdir()}
    need(expected == actual, '输出帧集合不符：缺少或有多余文件')
    for row in plan['frames']:
        path = folder / seq.filename(row['frame'])
        need(digest_file(path) == hashes[row['source']], f'{path.name} 的摘要与交接单不符')
    return plan


def reconcile(package, src):
    plan, seq, original = read_manifest(package / 'manifest.json')
    files = clean_scan(src, seq)
    current = set(files)
    old = set(original)
    changed = {n for n in current & old
               if digest_file(src / seq.filename(n), files[n]) != original[n]}
    lost = old - current
    returned = current - old
    pending = set(seq.numbers()) - current - old
    stale = lost | changed
    affected = set()
    latest_original = None
    for row in plan['frames']:
        n = row['frame']
        if n in current:
            latest_original = n
        changed_hold = row['operation'] == 'hold' and latest_original != row['source']
        if row['source'] in stale or n in returned or changed_hold:
            affected.add(n)
    need(files == clean_scan(src, seq), '回查期间源目录发生变化')
    return {label: intervals(sorted(values)) for label, values in (
        ('recovered', returned), ('still_missing', pending), ('changed_originals', changed),
        ('lost_originals', lost), ('affected_outputs', affected))}


def show_ranges(ranges):
    return ', '.join(str(a) if a == b else f'{a}–{b}' for a, b in ranges) or '无'


def display_plan(plan):
    counts = Counter(row['operation'] for row in plan['frames'])
    print(f"{len(plan['frames'])} 帧 · 原图 {counts['copy']} · 保持 {counts['hold']} · 指定 {counts['remap']}")


def main():
    parser = argparse.ArgumentParser(description='补帧交接单：将稀疏渲染按原帧号交片')
    cmds = parser.add_subparsers(dest='action', required=True)
    audit_cmd = cmds.add_parser('audit', help='只读审计，输出缺帧区间')
    plan_cmd = cmds.add_parser('plan', help='写新计划，记录原图摘要与供帧选择')
    for p in [audit_cmd, plan_cmd]:
        p.add_argument('source', type=Path, help='单个渲染目录')
        p.add_argument('pattern', help='固定宽度文件名，如 shot.%%04d.png')
        p.add_argument('span', help='首帧:尾帧（均包含）')
    audit_cmd.add_argument('--json', action='store_true', help='输出结构化审计')
    plan_cmd.add_argument('output', type=Path, help='新的 JSON 文件')
    plan_cmd.add_argument('--hold', action='store_true', help='其余缺帧取最近的前方原图')
    plan_cmd.add_argument('--map', action='append', default=[], metavar='缺帧=供帧', help='可重复')
    p = cmds.add_parser('apply', help='复查计划，将完整副本写入新目录')
    p.add_argument('plan', type=Path)
    p.add_argument('source', type=Path)
    p.add_argument('output', type=Path)
    p = cmds.add_parser('verify', help='逐帧校验已交付副本，支持脱离源目录')
    p.add_argument('package', type=Path)
    p = cmds.add_parser('reconcile', help='将交接单与补渲后的源图对账')
    p.add_argument('package', type=Path)
    p.add_argument('source', type=Path)
    p.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        if args.action == 'verify':
            display_plan(verify(args.package))
            print('逐帧摘要一致')
            return 0
        src = args.source.resolve(strict=True)
        need(src.is_dir(), '源路径必须是目录')
        if args.action == 'reconcile':
            report = reconcile(args.package, src)
            if args.json:
                print(json.dumps(report, ensure_ascii=False))
            else:
                labels = ['新到原图', '仍待补渲', '变更原图', '失去原图', '需复核的交付帧']
                for label, ranges in zip(labels, report.values()):
                    print(f'{label}：{show_ranges(ranges)}')
            return 3 if report['affected_outputs'] else 0
        if args.action == 'apply':
            display_plan(apply_plan(args.plan, src, args.output))
            print(f'已导出 {args.output}')
            return 0
        seq = sequence_args(args.pattern, args.span)
        if args.action == 'plan':
            display_plan(make_plan(src, seq, args.output, args.hold, parse_maps(args.map)))
            print(f'已写计划 {args.output}')
            return 0
        files, issues = scan(src, seq)
        report = audit(seq, files, issues)
        if args.json:
            print(json.dumps(report, ensure_ascii=False))
        else:
            gaps = show_ranges(report['missing'])
            print(f'{seq.pattern}  {seq.first}–{seq.last}  实有 {len(files)} 帧')
            print(f'缺帧：{gaps}')
            for issue in issues:
                print(f'问题：{issue}')
        return 2 if issues else 3 if report['missing'] else 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f'framehold: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
