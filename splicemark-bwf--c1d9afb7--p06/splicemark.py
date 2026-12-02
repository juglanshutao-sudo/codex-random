#!/usr/bin/env python3
"""Align broadcast WAV recordings by their embedded sample clocks."""
import argparse
import contextlib
import ctypes
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile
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
    if stride > 65535 or stride * first.rate > U32:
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
    spec = dict(schema='splicemark/1', mode=mode, start_date=dt.date.fromordinal(day).isoformat(),
                start_reference=ref, rate=first.rate, bits=first.width*8, channels=channels,
                frames=end-start, pcm_bytes=length, sources=entries)
    wave_header(spec)  # Validate exact RIFF layout even when only planning.
    return spec


def wave_header(spec):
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
    if riff_size > U32:
        raise ValueError('assembly exceeds classic RIFF/WAVE size; use intersection')
    return b'RIFF' + struct.pack('<I', riff_size) + header + b'data' + struct.pack('<I', length)


def render(out, sources, spec):
    out.write(wave_header(spec))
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


def publish_directory(staging, output):
    """Atomically rename an entire directory without replacing any destination."""
    if os.name == 'nt':
        # Windows os.rename rejects existing destinations, including directories.
        os.rename(staging, output)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    source, target = os.fsencode(staging), os.fsencode(output)
    if sys.platform.startswith('linux') and hasattr(libc, 'renameat2'):
        # AT_FDCWD and RENAME_NOREPLACE (Linux renameat2).
        rc = libc.renameat2(-100, source, -100, target, 1)
    elif sys.platform == 'darwin' and hasattr(libc, 'renamex_np'):
        rc = libc.renamex_np(source, target, 4)  # RENAME_EXCL on Darwin
    else:
        raise OSError('atomic no-replace directory rename unavailable on this platform')
    if rc != 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(output))


def assemble(output, sources, spec):
    if os.path.lexists(output):
        raise FileExistsError(f'output already exists: {output}')
    # Staging and final paths reside on the same filesystem. A killed writer
    # can leave its private staging folder but never reserves the output name.
    staging = Path(tempfile.mkdtemp(dir=output.parent, prefix=f'.{output.name}.staging-'))
    try:
        with (staging/'audition.wav').open('xb') as out:
            render(out, sources, spec)
        (staging/'map.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        publish_directory(staging, output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def checked_map(bundle, sources):
    manifest = json.loads((bundle/'map.json').read_text(encoding='utf-8'))
    if not isinstance(manifest, dict) or manifest.get('mode') not in ('union', 'intersection'):
        raise ValueError('map.json: invalid mode or structure')
    expected = plan(sources, manifest['mode'])

    def check(name, got, want):
        if json.dumps(got, sort_keys=True) != json.dumps(want, sort_keys=True):
            raise ValueError(f'map.json: {name} differs from source timeline')

    for key, value in expected.items():
        if key != 'sources':
            check(key, manifest.get(key), value)
    entries = manifest.get('sources')
    if not isinstance(entries, list) or len(entries) != len(sources):
        raise ValueError('map.json: source count differs')
    for index, (entry, wanted) in enumerate(zip(entries, expected['sources']), start=1):
        if not isinstance(entry, dict):
            raise ValueError(f'map.json: invalid source {index}')
        for key, value in wanted.items():
            got = entry.get(key)
            if key == 'file' and isinstance(got, str):
                # Moving an archive may change its parent path.
                got, value = Path(got).name, Path(value).name
            check(f'source {index} {key}', got, value)
    if not isinstance(manifest.get('pcm_sha256'), str) or not re.fullmatch('[0-9a-f]{64}', manifest['pcm_sha256']):
        raise ValueError('map.json: missing or invalid pcm_sha256')
    return manifest


def verify(bundle, sources):
    manifest = checked_map(bundle, sources)
    wav = bundle/'audition.wav'
    proof = []
    frame_hash = hashlib.sha256()
    with wav.open('rb') as stream:
        master = scan(wav, stream)
        seconds = master.ref // master.rate
        start_clock = f'{seconds//3600:02}:{seconds//60%60:02}:{seconds%60:02}'
        if master.clock != start_clock:
            raise ValueError('audition.wav: origination_time differs from timeline')
        for key, actual in [('start_reference',master.ref), ('start_date',master.date.isoformat()),
                            ('rate',master.rate), ('bits',master.width*8), ('channels',master.channels),
                            ('frames',master.frames)]:
            if actual != manifest[key]:
                raise ValueError(f'audition.wav: {key} differs from source timeline')
        # Read the exported PCM and deinterleave it by source. The comparison
        # uses source and master dates/clocks directly, independently of the
        # renderer's source_frames_used and output_frames_used instructions.
        stride = master.channels * master.width
        block_frames = max(1, 512 * 1024 // stride)
        source_hashes = [hashlib.sha256() for _ in sources]
        stream.seek(master.data)
        for pos in range(0, master.frames, block_frames):
            count = min(block_frames, master.frames-pos)
            output = stream.read(count*stride)
            if len(output) != count*stride:
                raise ValueError('audition.wav: file changed during verification')
            frame_hash.update(output)
            channel_offset = 0
            for src, digest in zip(sources, source_hashes):
                src_stride = src.channels * src.width
                # Local source frame corresponding to the first output frame of this block.
                local = master.start + pos - src.start
                left = min(count, max(0, -local))
                right = min(count, max(0, src.frames-local))
                expected = bytearray(count * src_stride)
                if right > left:
                    src.stream.seek(src.data + (local+left) * src_stride)
                    copied = src.stream.read((right-left)*src_stride)
                    if len(copied) != (right-left)*src_stride:
                        raise ValueError(f'{src.path}: source changed during verification')
                    digest.update(copied)
                    expected[left*src_stride:right*src_stride] = copied
                for lane in range(src_stride):
                    actual_lane = output[channel_offset*master.width+lane::stride]
                    expected_lane = expected[lane::src_stride]
                    if actual_lane != expected_lane:
                        delta = next(i for i,(a,b) in enumerate(zip(actual_lane, expected_lane)) if a != b)
                        channel = channel_offset + lane // master.width + 1
                        origin = f'source frame {local+delta}' if left <= delta < right else 'zero padding'
                        raise ValueError(f'{src.path}: output frame {pos+delta}, channel {channel} differs from {origin}')
                channel_offset += src.channels
        for source, digest in zip(sources, source_hashes):
            proof.append(dict(file=str(source.path),
                              source_frames=[max(0,master.start-source.start), min(source.frames,master.end-source.start)],
                              selected_pcm_sha256=digest.hexdigest()))
    if frame_hash.hexdigest() != manifest['pcm_sha256']:
        raise ValueError('map.json: pcm_sha256 differs from verified output')
    return dict(verified=True, frames=master.frames, channels=master.channels,
                pcm_sha256=frame_hash.hexdigest(), sources=proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for command, help_text in [('plan','preview offsets and projected size'), ('assemble','write audition.wav and map.json')]:
        p = commands.add_parser(command, help=help_text)
        p.add_argument('sources', nargs='+', type=Path, help='BWFs in desired channel order')
        p.add_argument('--mode', choices=['union','intersection'], required=True)
        if command == 'assemble':
            p.add_argument('-o', '--output', type=Path, required=True, help='new output directory')
    audit = commands.add_parser('verify', help='check published WAV and map against the original recordings')
    audit.add_argument('bundle', type=Path, help='directory containing audition.wav and map.json')
    audit.add_argument('sources', nargs='+', type=Path, help='original BWFs in original channel order')
    args = parser.parse_args()
    try:
        if len(args.sources) < 2:
            raise ValueError('provide two or more recordings')
        with contextlib.ExitStack() as stack:
            sources = [scan(p, stack.enter_context(p.open('rb'))) for p in args.sources]
            if args.command == 'verify':
                print(json.dumps(verify(args.bundle, sources), ensure_ascii=False, indent=2))
                return
            spec = plan(sources, args.mode)
            if args.command == 'plan':
                print(json.dumps(spec, ensure_ascii=False, indent=2))
                return
            assemble(args.output, sources, spec)
        print(f"{args.output}/audition.wav  {spec['frames']} frames × {spec['channels']} channels  PCM SHA256 {spec['pcm_sha256']}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f'splicemark: {exc}\n')


if __name__ == '__main__':
    main()
