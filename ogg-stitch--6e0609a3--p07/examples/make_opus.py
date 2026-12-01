"""Generate a tiny playable two-chain recording using two original sine tones."""
import subprocess
from pathlib import Path


def tone(hz, serial):
    return subprocess.check_output([
        'ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'sine=f={hz}:r=48000:d=0.10',
        '-c:a', 'libopus', '-b:a', '24000', '-fflags', '+bitexact', '-flags:a', '+bitexact',
        '-serial_offset', str(serial), '-map_metadata', '-1', '-f', 'ogg', '-'])


if __name__ == '__main__':
    Path(__file__).with_name('two-tones.opus').write_bytes(tone(440, 117) + tone(660, 118))
