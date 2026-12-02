"""Optionally accept an existing SDL disk capture, otherwise perform full playback."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ALBUM = HERE.parent.parent/'release'/'one-ear-two-lines.flac'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--captured',type=Path)
args = parser.parse_args()
with TemporaryDirectory(dir=HERE) as temporary:
    capture = args.captured or Path(temporary)/'played.pcm'
    if not args.captured:
        env = dict(os.environ,SDL_AUDIODRIVER='disk',SDL_DISKAUDIOFILE=str(capture))
        subprocess.run(['ffplay','-nostats','-hide_banner','-autoexit','-nodisp','-volume','100',str(ALBUM)],env=env,check=True,timeout=95)
    audio = capture.read_bytes()
    source = subprocess.check_output(['ffmpeg','-v','error','-i',str(ALBUM),'-f','s16le','-'])
    position = audio.find(source)
    assert position >= 0 and position % 4 == 0 and not any(audio[:position]) and not any(audio[position+len(source):])
    print(json.dumps(dict(player='ffplay, SDL disk audio driver',device='file sink, no acoustic monitoring',playback_bytes=len(audio),reference_bytes=len(source),leading_padding_frames=position//4,trailing_padding_frames=(len(audio)-position-len(source))//4,match='all decoded PCM frames',pcm_sha256=hashlib.sha256(source).hexdigest()),indent=2))
