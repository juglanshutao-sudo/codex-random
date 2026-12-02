#!/bin/sh
# Optional environment-specific trial with two installed Freedesktop recordings.
# Usage: sh evidence/real-audio-check.sh /new/path
set -eu
base=${2:-/usr/share/sounds/freedesktop/stereo}
dest=$1
mkdir "$dest"
for side in left right; do
    original="$base/audio-channel-front-$side.oga"
    sha256sum "$original"
    ffmpeg -nostdin -v error -i "$original" -map_metadata -1 -c:a pcm_s16le -ar 44100 -ac 2 "$dest/$side.wav"
done
python3 - "$dest" <<'PY'
import sys, wave
from pathlib import Path
root=Path(sys.argv[1])
def load(name):
    with wave.open(str(root / name),"rb") as f:
        return f.readframes(f.getnframes())
left=load("left.wav")
right=load("right.wav")
# Trim to a whole sector to place a file boundary on the CD grid.
left=left[:len(left)//2352*2352]
def save(path, pcm):
    with wave.open(str(root/path),"wb") as f:
        f.setparams((2,2,44100,0,"NONE","not compressed"))
        f.writeframes(pcm)
save("left.wav",left)
save("image.wav",left+right)
sectors=len(left)//2352
def time(secs):
    return f"{secs//4500:02}:{secs//75%60:02}:{secs%75:02}"
base='TRACK 01 AUDIO\nINDEX 01 00:00:00\nTRACK 02 AUDIO\nINDEX 00 '+time(sectors-3)+'\n'
(root/"image.cue").write_text('FILE image.wav WAVE\n'+base+'INDEX 01 '+time(sectors))
(root/"split.cue").write_text('FILE left.wav WAVE\n'+base+'FILE right.wav WAVE\nINDEX 01 00:00:00')
print("real test sectors in left file", sectors, "right sample frames", len(right)//4)
PY
python3 index00.py compare "$dest/image.cue" "$dest/split.cue" > "$dest/comparison.json"
python3 - "$dest/comparison.json" <<'PY'
import json, sys
r=json.load(open(sys.argv[1]))
print({k:r[k] for k in ("equivalent", "left_frames","right_frames")})
PY
python3 index00.py export "$dest/split.cue" "$dest/out" --policy separate
python3 index00.py verify "$dest/split.cue" "$dest/out"
python3 index00.py rebuild "$dest/out" "$dest/rebuilt.wav"
cmp "$dest/image.wav" "$dest/rebuilt.wav"
