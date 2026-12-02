#!/usr/bin/env python3
"""Ogg Stitch CLI."""
import argparse
import contextlib
import json
import mmap
import os
import sys
import tempfile
from pathlib import Path

from stitch import Inspector


@contextlib.contextmanager
def mapping(path):
    with path.open('rb') as source:
        if os.fstat(source.fileno()).st_size:
            with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
                yield data
        else:
            yield b''


def atomic_write(target, chunks):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.ogg-stitch-',
                                         delete=False) as out:
            temporary = out.name
            for chunk in chunks:
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, target)
        temporary = None
    finally:
        if temporary:
            os.unlink(temporary)


def text_report(report):
    yield f"{report['input_bytes']} bytes · {len(report['pages'])} verified pages · {len(report['packets'])} packet records · {len(report['issues'])} findings\n"
    for packet in report['packets']:
        spans = ' '.join(f"[{s['start']},{s['end']})@{s['page']}" for s in packet['spans'])
        reasons = ','.join(packet['reasons'])
        yield f"{packet['id']:>14} {packet['status']:<8} {packet['bytes']:>7} B  {spans} {reasons}\n"
    for issue in report['issues']:
        yield f"! {issue['offset']}  {issue['code']}  {json.dumps(issue, ensure_ascii=False)}\n"


def main():
    parser = argparse.ArgumentParser(description='按 Ogg 物理页追踪逻辑包及其原始字节。')
    sub = parser.add_subparsers(dest='command', required=True)
    inspect = sub.add_parser('inspect', help='列出包、源字节范围和诊断')
    extract = sub.add_parser('extract', help='原子导出一个可确认完整的逻辑包')
    for cmd in (inspect, extract):
        cmd.add_argument('input', type=Path)
        cmd.add_argument('--resync-limit', type=int, default=1048576,
                         help='每次失步查找新页起点的最大字节距离，默认 1048576')
    inspect.add_argument('--json', action='store_true', help='含全部页和 lacing 的机器可读输出')
    inspect.add_argument('-o', '--output', type=Path)
    extract.add_argument('packet', help='报告中的 chain/serial/index，十进制')
    extract.add_argument('-o', '--output', type=Path, required=True)
    args = parser.parse_args()
    if args.resync_limit < 0:
        parser.error('--resync-limit 应为非负整数')
    try:
        if args.output and args.output.exists() and args.input.samefile(args.output):
            raise ValueError('输出路径与输入文件相同')
        with mapping(args.input) as data:
            report = Inspector().run(data, args.resync_limit)
            if args.command == 'extract':
                packet = next((p for p in report['packets'] if p['id'] == args.packet), None)
                if packet is None:
                    raise ValueError(f'找不到包 {args.packet}')
                if packet['status'] != 'intact':
                    raise ValueError(f"包 {args.packet} 只有片段，原因 {', '.join(packet['reasons'])}")
                atomic_write(args.output, (data[s['start']:s['end']] for s in packet['spans']))
                return 0
            lines = ([json.dumps(report, ensure_ascii=False, indent=2) + '\n']
                     if args.json else text_report(report))
            if args.output:
                atomic_write(args.output, (line.encode('utf-8') for line in lines))
            else:
                sys.stdout.writelines(lines)
            return int(bool(report['issues']))
    except (OSError, ValueError, OverflowError) as exc:
        print(f'ogg-stitch: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
