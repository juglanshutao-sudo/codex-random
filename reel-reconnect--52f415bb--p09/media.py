"""Read local CFR video evidence. All interval arithmetic uses fractions."""
import hashlib
import json
import re
import subprocess
from fractions import Fraction


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def rate(number):
    value = Fraction(str(number))
    if value <= 0:
        raise ValueError('nonpositive rate')
    # OTIO stores rates as doubles. Recover common broadcast rational values
    # only within numerical serialization error, not from rounded 23.976.
    for nominal in (24, 30, 48, 60, 120):
        ntsc = Fraction(nominal * 1000, 1001)
        if abs(ntsc - value) < Fraction(1, 10**8):
            return ntsc
    return value


def timecode_frame(value, fps):
    m = re.fullmatch(r'(\d\d):(\d\d):(\d\d)([:;])(\d\d)', value)
    if not m:
        raise ValueError('unrecognized timecode')
    hours, minutes, seconds, separator, frames = m.groups()
    h, m, s, f = map(int, (hours, minutes, seconds, frames))
    nominal = round(fps)
    if h >= 24 or m >= 60 or s >= 60 or f >= nominal:
        raise ValueError('invalid timecode field')
    total = ((h * 60 + m) * 60 + s) * nominal + f
    if separator == ';':
        if fps not in (Fraction(30000, 1001), Fraction(60000, 1001)):
            raise ValueError('unsupported drop-frame rate')
        drops = nominal // 15
        if m % 10 and s == 0 and f < drops:
            raise ValueError('nonexistent drop-frame label')
        minutes_elapsed = h * 60 + m
        total -= drops * (minutes_elapsed - minutes_elapsed // 10)
    return total


def probe(path):
    args = ['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-select_streams', 'v']
    stat = path.stat()
    out = subprocess.run([*args, '-show_streams', '-show_format', '-of', 'json', str(path)],
                         capture_output=True, text=True, timeout=90)
    if out.returncode:
        raise ValueError('unreadable media')
    metadata = json.loads(out.stdout)
    streams = metadata['streams']
    if len(streams) != 1 or streams[0].get('disposition', {}).get('attached_pic'):
        raise ValueError('requires one video stream')
    stream = streams[0]
    fps = rate(stream['avg_frame_rate'])
    tb = Fraction(stream['time_base'])
    # Decode and verify each presentation time. One tick accounts for muxers
    # which round an otherwise regular cadence to integral container ticks.
    step = 1 / (fps * tb)
    first = last = None
    count = 0
    process = subprocess.Popen([*args, '-show_frames', '-show_entries',
                                'frame=best_effort_timestamp', '-of',
                                'compact=p=0:nk=0', str(path)],
                               stdout=subprocess.PIPE, text=True)
    try:
        for line in process.stdout:
            if not line.startswith('best_effort_timestamp='):
                continue
            pos = int(line.partition('=')[2].split('|')[0].strip())
            if first is None:
                first = pos
            if (last is not None and pos <= last) or abs(pos-first-count*step) > 1:
                raise ValueError('variable or inconsistent frame cadence')
            last = pos
            count += 1
    finally:
        process.stdout.close()
        if process.poll() is None:
            # Normally EOF has already arrived. wait() lets ffprobe report
            # errors; stop a writer only when validation has raised early.
            import sys
            if sys.exc_info()[0]:
                process.kill()
        status = process.wait()
    if status or not count or ('nb_frames' in stream and int(stream['nb_frames']) != count):
        raise ValueError('incomplete frame table')
    tags = {k.lower():v for location in (metadata.get('format', {}), stream)
            for k, v in location.get('tags', {}).items()}
    tc = tags.get('timecode')
    first_frame = timecode_frame(tc, fps) if tc else None
    fingerprint = digest(path)
    after = path.stat()
    if (stat.st_ino, stat.st_size, stat.st_mtime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError('changed during inspection')
    return dict(fps=str(fps), frames=count, timecode=tc, timecode_frame=first_frame,
                reel=tags.get('reel_name') or tags.get('tape_name'), width=stream['width'], height=stream['height'], sha256=fingerprint)
