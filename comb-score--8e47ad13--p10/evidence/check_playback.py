"""Capture SDL2's native S16 stereo output; check the complete rendered PCM."""
import os
from pathlib import Path
import subprocess
import tempfile
import wave

root = Path(__file__).resolve().parents[1]
master = root / 'examples/take/master.wav'
with wave.open(str(master)) as w:
    params = w.getparams()
    expected = w.readframes(w.getnframes())
with tempfile.TemporaryDirectory() as scratch:
    capture = Path(scratch) / 'device.raw'
    env = dict(os.environ, SDL_AUDIODRIVER='disk', SDL_DISKAUDIOFILE=str(capture))
    # Pad after the music to let the device drain its final playback block.
    padded = Path(scratch) / 'padded.wav'
    with wave.open(str(padded), 'wb') as stream:
        stream.setparams(params)
        stream.writeframes(expected + bytes(params.framerate * 4 // 2))
    subprocess.run(['ffplay', '-loglevel', 'error', '-nodisp', '-autoexit',
                    str(padded)], env=env, check=True)
    actual = capture.read_bytes()
    offset = actual.find(expected)
    assert offset >= 0, 'expected PCM not found in playback device stream'
    print(f'Playback contains all {len(expected)//4} stereo PCM frames, byte offset {offset}.')
