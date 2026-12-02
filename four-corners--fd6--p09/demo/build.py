"""Reproduce the distributed edition including the five performance tracks and one rehearsal exchange."""
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
cli = [sys.executable, str(here.parent / 'four_corners.py')]
subprocess.run([*cli, 'score', here/'four-corners.pdf'], check=True)
subprocess.run([*cli, 'midi', here/'four-corners.mid'], check=True)
with tempfile.TemporaryDirectory() as tmp:
    tracks = [(part,['audio','--part',part]) for part in ('square','treble','alto','tenor','bass')]
    tracks.append(('alto-exchange',['rehearse','--part','alto','--bpm','84']))
    for name,(command,*args) in tracks:
        pcm = Path(tmp) / (name+'.wav')
        subprocess.run([*cli,command,pcm,*args],check=True)
        subprocess.run(['ffmpeg','-v','error','-y','-i',pcm,'-c:a','libmp3lame',
                        '-b:a','80k','-metadata','artist=Codex Music Workshop',
                        '-metadata',f'title=Four Corners / {name}',here/(name+'.mp3')],check=True)
