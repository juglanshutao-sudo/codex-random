#!/usr/bin/env bash
# Build a real, eight-second timecoded review slate with chapter metadata.
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:?Pass a new .mkv output path}"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
export XDG_CACHE_HOME="$tmp/cache"
python3 -B conductor.py export examples/shutter-alley.mid --format ffmetadata --start '00:59:58;18' --out "$tmp/cues.ffmeta"
# FFmpeg independently renders the reference timecode on the picture.
filter="drawtext=font='DejaVu Sans Mono':text='SHUTTER ALLEY   /   29.97 DF':fontsize=13:fontcolor=0x9fc7b9:x=20:y=12"
filter+=",drawtext=font='DejaVu Sans Mono':timecode='00\:59\:58;18':timecode_rate=30000/1001:fontsize=34:fontcolor=0xf7f4df:x=18:y=38"
ffmpeg -v error -n -f lavfi -i 'color=c=0x18302d:s=320x96:r=30000/1001:d=8' \
  -f ffmetadata -i "$tmp/cues.ffmeta" -map 0:v -map_chapters 1 -vf "$filter" \
  -c:v libx264 -pix_fmt yuv420p -crf 22 -preset veryfast "$out"
