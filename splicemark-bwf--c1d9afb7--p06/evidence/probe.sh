#!/bin/sh
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
ffmpeg -v error -f lavfi -i 'aevalsrc=0.1*t:s=96000:d=0.05' -c:a pcm_s24le -write_bext 1 -metadata origination_date=2026-12-01 -metadata origination_time=13:30:00 -metadata time_reference=4665600000 "$work/probe.wav"
ffprobe -v error -show_entries format_tags=date,creation_time,time_reference -of json "$work/probe.wav"
python3 - "$work/probe.wav" <<'PY'
import struct, sys
from pathlib import Path
raw = Path(sys.argv[1]).read_bytes()
pos = 12
while pos < len(raw):
    key, size = struct.unpack_from('<4sI', raw, pos)
    if key == b'bext':
        low, high = struct.unpack_from('<II', raw, pos + 8 + 338)
        print('words', low, high, 'sample reference', (high << 32) | low)
        assert ((high << 32) | low) == 4665600000
        break
    pos += 8 + size + size % 2
else:
    raise ValueError('no bext chunk')
PY
