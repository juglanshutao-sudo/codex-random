#!/bin/sh
# Reproduce the selected recording, sibling editions, PCM transport check and meters.
set -eu
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out=${1:?Usage: sh verify.sh EMPTY_OUTPUT_DIRECTORY}
mkdir -p "$out"
if [ -n "$(ls -A "$out")" ]; then
    echo "Verification output directory must be empty." >&2
    exit 2
fi
python -m unittest -v
python porcelain.py render "$out/edition.wav" --score edition/811.csv
python porcelain.py render "$out/811-repeat.wav" --seed 811
for seed in 73 2601; do
    python porcelain.py render "$out/$seed.wav" --seed "$seed"
done
ffmpeg -v error -i edition/porcelain-hours.opus -f s16le -ac 2 -ar 48000 "$out/decoded.pcm"
SDL_AUDIODRIVER=disk SDL_DISKAUDIOFILE="$out/played.pcm" SDL_DISKAUDIODELAY=1 \
    ffplay -v warning -nostats -nodisp -autoexit edition/porcelain-hours.opus
python audit.py "$out"
