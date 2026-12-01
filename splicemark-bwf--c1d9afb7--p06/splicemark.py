#!/usr/bin/env python3
"""Align broadcast WAV recordings by their embedded sample clocks."""
import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
from dataclasses import dataclass
from typing import BinaryIO

GUID_PCM = bytes.fromhex("0100000000001000800000aa00389b71")
DAY = 86400
U32 = 0xffffffff


@dataclass
class Source:
    path: Path
    stream: BinaryIO
    date: dt.date
    clock: str
    ref: int
    channels: int
    rate: int
    width: int
    data: int
    frames: int

    @property
    def start(self):
        return self.date.toordinal() * DAY * self.rate + self.ref

    @property
    def end(self):
        return self.start + self.frames


def scan(path, stream):
    """Read only required fixed-length metadata, walking the RIFF chunk table."""
    def fail(message):
        raise ValueError(f'{path}: {message}')

    header = stream.read(12)
    if len(header) != 12 or header[:4] != b'RIFF' or header[8:] != b'WAVE':
        fail('expected a RIFF/WAVE file')
    stop = 8 + struct.unpack_from('<I', header, 4)[0]
    if stop != os.fstat(stream.fileno()).st_size:
        fail('invalid RIFF size or truncated recording')
    fields = {}
    while stream.tell() < stop:
        hdr = stream.read(8)
        if len(hdr) != 8:
            fail('incomplete chunk header')
        key, size = struct.unpack('<4sI', hdr)
        pos = stream.tell()
        after = pos + size + size % 2
        if after > stop:
            fail('chunk extends beyond RIFF bounds')
        if key in (b'fmt ', b'bext', b'data'):
            if key in fields:
                fail(f'duplicate {key!r} chunk')
            fields[key] = (pos, size)
        stream.seek(after)
    if any(k not in fields for k in (b'fmt ', b'bext', b'data')):
        fail('required fmt, bext or data chunk missing')
    pos, size = fields[b'fmt ']
    stream.seek(pos)
    fmt = stream.read(min(size, 40))
    if len(fmt) < 16:
        fail('short PCM format chunk')
    tag, nc, rate, byte_rate, align, bits = struct.unpack_from('<HHIIHH', fmt)
    if tag == 65534:
        if (len(fmt) < 40 or not 22 <= struct.unpack_from('<H', fmt, 16)[0] <= size-18
                or fmt[24:40] != GUID_PCM or struct.unpack_from('<H', fmt, 18)[0] != bits):
            fail('unsupported extensible PCM format or valid bits')
    elif tag != 1:
        fail('expected integer PCM')
    width = bits // 8
    if bits not in (16, 24, 32) or nc < 1 or rate < 1 or align != nc * width or byte_rate != rate * align:
        fail('invalid or unsupported PCM format')
    data, length = fields[b'data']
    if length == 0 or length % align:
        fail('empty or incomplete PCM frame in data')
    pos, size = fields[b'bext']
    if size < 602:
        fail('short bext chunk')
    stream.seek(pos + 320)
    raw_date, raw_time, ref, version = struct.unpack('<10s8sQH', stream.read(28))
    if version > 2:
        fail('unsupported bext version')
    try:
        match = re.fullmatch(rb'([0-9]{4})[ -~]([0-9]{2})[ -~]([0-9]{2})', raw_date)
        if not match:
            raise ValueError
        date = dt.date(*map(int, match.groups()))
    except ValueError:
        fail('invalid bext origination date')
    try:
        match = re.fullmatch(rb'([0-9]{2})[ -~]([0-9]{2})[ -~]([0-9]{2})', raw_time)
        if not match:
            raise ValueError
        time = dt.time(*map(int, match.groups()))
    except ValueError:
        fail('invalid bext origination time')
    if ref >= DAY * rate:
        fail('first sample lies outside samples since midnight')
    return Source(path, stream, date, time.isoformat(), ref, nc, rate, width, data, length // align)


def plan(sources, mode):
    first = sources[0]
    if any(s.rate != first.rate for s in sources):
        raise ValueError('sample rate mismatch')
    if any(s.width != first.width for s in sources):
        raise ValueError('PCM bit depth mismatch')
    if mode == 'union':
        start, end = min(s.start for s in sources), max(s.end for s in sources)
    else:
        start, end = max(s.start for s in sources), min(s.end for s in sources)
    if start >= end:
        raise ValueError('no common overlap between all recordings')
    day, ref = divmod(start, DAY * first.rate)
    channels = sum(s.channels for s in sources)
    stride = channels * first.width
    length = (end - start) * stride
    if stride > 65535 or stride * first.rate > U32 or length + 680 + length%2 > U32:
        raise ValueError('assembly exceeds classic RIFF/WAVE size or channel limits; use intersection')
    next_channel = 1
    entries = []
    for s in sources:
        left, right = max(start, s.start), min(end, s.end)
        entries.append(dict(file=str(s.path), origination_date=s.date.isoformat(), origination_time=s.clock,
                            time_reference=s.ref, frames=s.frames,
                            channels_out=list(range(next_channel, next_channel+s.channels)),
                            offset_from_output_start=s.start-start, source_frames_used=[left-s.start, right-s.start],
                            output_frames_used=[left-start, right-start],
                            pad_before=left-start, pad_after=end-right))
        next_channel += s.channels
    return dict(schema='splicemark/1', mode=mode, start_date=dt.date.fromordinal(day).isoformat(),
                start_reference=ref, rate=first.rate, bits=first.width*8, channels=channels,
                frames=end-start, pcm_bytes=length, sources=entries)


def write_header(out, spec):
    channels, rate, bits = (spec[k] for k in ('channels', 'rate', 'bits'))
    stride = channels * (bits//8)
    fmt = struct.pack('<HHIIHHHHI', 65534, channels, rate, rate*stride, stride, bits, 22, bits, 0) + GUID_PCM
    meta = bytearray(602)
    desc = b'Time-aligned audition; see map.json for channel assignments.'
    meta[:len(desc)] = desc
    meta[256:266] = b'Splicemark'
    meta[320:330] = spec['start_date'].encode()
    seconds = spec['start_reference'] // rate
    meta[330:338] = f'{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}'.encode()
    struct.pack_into('<Q', meta, 338, spec['start_reference'])
    header = b'WAVEfmt ' + struct.pack('<I', len(fmt)) + fmt + b'bext' + struct.pack('<I', len(meta)) + meta
    length = spec['pcm_bytes']
    riff_size = len(header) + 8 + length + length%2
    out.write(b'RIFF' + struct.pack('<I', riff_size) + header + b'data' + struct.pack('<I', length))


def render(out, sources, spec):
    write_header(out, spec)
    width = spec['bits']//8
    stride = spec['channels'] * width
    block = max(1, (512 * 1024)//stride)
    digest = hashlib.sha256()
    for pos in range(0, spec['frames'], block):
        count = min(block, spec['frames']-pos)
        buf = bytearray(count * stride)
        for src, info in zip(sources, spec['sources']):
            left, right = info['output_frames_used']
            lo, hi = max(pos, left), min(pos+count, right)
            if lo >= hi:
                continue
            src_stride = src.channels*width
            src_frame = info['source_frames_used'][0] + lo - left
            src.stream.seek(src.data + src_frame*src_stride)
            nbytes = (hi-lo)*src_stride
            pcm = src.stream.read(nbytes)
            if len(pcm) != nbytes:
                raise ValueError(f'{src.path}: source changed during read')
            # Each stepped assignment copies one byte lane for an entire block.
            target = (lo-pos)*stride + (info['channels_out'][0]-1)*width
            for lane in range(src_stride):
                i = target + lane
                buf[i:i+(hi-lo)*stride:stride] = pcm[lane::src_stride]
        digest.update(buf)
        out.write(buf)
    if spec['pcm_bytes'] % 2:
        out.write(b'\0')
    spec['pcm_sha256'] = digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command, help_text in [('plan','preview offsets and projected size'), ('assemble','write audition.wav and map.json')]:
        p = commands.add_parser(command, help=help_text)
        p.add_argument('sources', nargs='+', type=Path, help='BWFs in desired channel order')
        p.add_argument('--mode', choices=['union','intersection'], required=True)
        if command == 'assemble':
            p.add_argument('-o', '--output', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    try:
        if len(args.sources) < 2:
            raise ValueError('provide two or more recordings')
        with contextlib.ExitStack() as stack:
            sources = [scan(p, stack.enter_context(p.open('rb'))) for p in args.sources]
            spec = plan(sources, args.mode)
            if args.command == 'plan':
                print(json.dumps(spec, ensure_ascii=False, indent=2))
                return
            args.output.mkdir()
            try:
                with (args.output / 'audition.wav').open('xb') as out:
                    render(out, sources, spec)
                (args.output/'map.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            except BaseException:
                shutil.rmtree(args.output)
                raise
        print(f"{args.output}/audition.wav  {spec['frames']} frames × {spec['channels']} channels  PCM SHA256 {spec['pcm_sha256']}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f'splicemark: {exc}\n')


if __name__ == '__main__':
    main()
