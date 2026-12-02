"""Reproduce the distributed edition including the five MP3 practice tracks."""
import subprocess
import sys
import tempfile
from pathlib import Path

here = Path(__file__).resolve().parent
cli = [sys.executable, str(here.parent / 'four_corners.py')]
subprocess.run([*cli, 'score', here/'four-corners.pdf'], check=True)
subprocess.run([*cli, 'midi', here/'four-corners.mid'], check=True)
with tempfile.TemporaryDirectory() as tmp:
    for part in ('square','treble','alto','tenor','bass'):
        pcm = Path(tmp) / (part+'.wav')
        subprocess.run([*cli,'audio',pcm,'--part',part],check=True)
        subprocess.run(['ffmpeg','-v','error','-y','-i',pcm,'-c:a','libmp3lame',
                        '-b:a','80k','-metadata','artist=Codex Music Workshop',
                        '-metadata',f'title=Four Corners / {part}',here/(part+'.mp3')],check=True)
