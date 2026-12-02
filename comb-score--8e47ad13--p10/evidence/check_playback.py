"""Capture SDL2's native S16 stereo output; check the complete rendered PCM."""
import os
from pathlib import Path
import subprocess
import tempfile
import wave

root = Path(__file__).resolve().parents[1]
master = root / 'examples/take/master.wav'
with wave.open(str(master)) as w:
    expected = w.readframes(w.getnframes())
with tempfile.TemporaryDirectory() as scratch:
    capture = Path(scratch) / 'device.raw'
    env = dict(os.environ, SDL_AUDIODRIVER='disk', SDL_DISKAUDIOFILE=str(capture))
    # Pad after the music to let the device drain its final playback block.
    subprocess.run(['ffplay', '-loglevel', 'error', '-nodisp', '-autoexit',
                    '-af', 'apad=pad_dur=0.25', str(master)], env=env, check=True)
    actual = capture.read_bytes()
    offset = actual.find(expected)
    assert offset >= 0, 'expected PCM not found in playback device stream'
    print(f'Playback contains all {len(expected)//4} stereo PCM frames, byte offset {offset}.')
