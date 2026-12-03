"""Check PCM produced by the engine against an independently written note table."""
import array
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave


def inspect(folder):
    arrays = {}
    rows = []
    left = [60, 71, 64, 67, 67, 64, 71, 60]
    right = [72, 62, 69, 65, 65, 69, 62, 72]
    for mode in ['stereo', 'swap', 'left', 'right']:
        with wave.open(str(folder / f'{mode}.wav'), 'rb') as f:
            assert (f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getnframes()) == (2, 2, 24000, 48000)
            data = array.array('h', f.readframes(f.getnframes()))
            if sys.byteorder != 'little':
                data.byteswap()
        arrays[mode] = [data[::2], data[1::2]]
        expected = (right, left) if mode == 'swap' else (left, right)
        for i in range(8):
            for ear, samples in enumerate(arrays[mode]):
                beat = samples[i*6000:(i+1)*6000]
                assert beat[0] == beat[-1] == 0
                peak = max(map(abs, beat))
                freq = None
                if (mode, ear) in [('left', 1), ('right', 0)]:
                    assert peak == 0
                else:
                    crossings = [j - beat[j] / (beat[j+1] - beat[j]) for j in range(150, 5849) if beat[j] <= 0 < beat[j+1]]
                    freq = (len(crossings)-1) * 24000 / (crossings[-1]-crossings[0])
                    target = 440 * 2 ** ((expected[ear][i]-69)/12)
                    assert abs(freq - target) < 0.2 and 6498 <= peak <= 6500
                rows.append(dict(mode=mode, beat=i+1, ear='LR'[ear], hz=round(freq, 4) if freq else None, peak=peak))
    assert arrays['stereo'] == arrays['swap'][::-1]
    assert arrays['stereo'] == [arrays['left'][0], arrays['right'][1]]
    return rows


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['node', Path(__file__).with_name('render.cjs'), tmp], check=True)
        print(json.dumps(inspect(Path(tmp)), indent=2))
