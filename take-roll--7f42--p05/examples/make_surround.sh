#!/bin/sh
# FFmpeg 7.1.5, six independently synthesized channels, 125 ms at 48 kHz.
set -eu
if [ "$#" -ne 1 ]; then
    echo "usage: sh examples/make_surround.sh NEW.wav" >&2
    exit 2
fi
ffmpeg -n -v error -f lavfi \
  -i 'aevalsrc=0.05*sin(2*PI*110*t)|0.04*sin(2*PI*165*t)|0.03*sin(2*PI*220*t)|0|0.02*sin(2*PI*330*t)|0.01*sin(2*PI*440*t):s=48000:d=0.125:c=5.1' \
  -c:a pcm_s24le -write_bext 1 -map_metadata -1 -metadata originator="Take Roll" \
  -metadata time_reference=216000000 "$1"
