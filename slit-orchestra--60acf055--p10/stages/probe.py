"""V0 exposure test, independent of the final authoring system."""
from pathlib import Path
import tempfile
from PIL import Image
import numpy as np

rate = 8000
with tempfile.TemporaryDirectory() as directory:
    path = Path(directory) / 'bars.png'
    y = np.arange(rate)
    bars = np.repeat(((y % 32 < 16) * 255).astype(np.uint8)[:, None], 12, axis=1)
    Image.fromarray(bars).save(path)
    with Image.open(path) as image:
        exposure = np.array(image).mean(axis=1) / 255
    ac = exposure - exposure.mean()
    frequency = np.argmax(abs(np.fft.rfft(ac)))
    print(f'8000 rows, period 32 rows; measured {frequency} Hz')
    assert frequency == 250
    for width in (1, 9, 33):
        blurred = np.convolve(ac, np.ones(width)/width, 'valid')
        print(f'slit={width:2d} rows   RMS={np.mean(blurred**2)**.5:.5f}')
