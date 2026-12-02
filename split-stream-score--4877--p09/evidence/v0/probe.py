"""Run the spike independently with Python, NumPy, and FFmpeg."""
from pathlib import Path
import json
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parent
sr, slot, duration = 24000, 3000, 1920
t = np.arange(duration) / sr
window = np.sin(np.pi * np.arange(duration) / (duration - 1)) ** 2

def tone(hz):
    return np.rint(10000 * window * np.sin(2 * np.pi * hz * t)).astype('<i2')

def round_trip(signal, name):
    cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 's16le', '-ac', '1', '-ar', str(sr), '-i', '-', '-flags', '+bitexact', '-fflags', '+bitexact', str(ROOT / name)]
    subprocess.run(cmd, input=signal.tobytes(), check=True)
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(ROOT / name), '-f', 's16le', '-'])
    return np.frombuffer(raw, '<i2').astype('int32')

reports = []
for gap in (2, 12):
    freq = 220 * 2 ** (gap / 12)
    a = np.zeros(24 * slot, '<i2')
    b = np.zeros_like(a)
    for k in range(24):
        if k % 4 == 3:
            continue
        target = b if k % 4 == 1 else a
        target[k * slot:k * slot + duration] = tone(freq if target is b else 220)
    decoded_a = round_trip(a, 'a.flac')
    decoded_b = round_trip(b, f'b-{gap}.flac')
    mix = round_trip(a + b, f'mix-{gap}.flac')
    peak_hz = np.argmax(np.abs(np.fft.rfft(decoded_b[slot:slot + duration], sr))) 
    error = int(np.abs(decoded_a + decoded_b - mix).max())
    rest = int(np.abs(mix.reshape(-1, slot)[3::4]).max())
    if gap == 2:
        reference_a = decoded_a.copy()
    assert error == rest == 0 and np.array_equal(reference_a, decoded_a)
    assert abs(peak_hz - freq) <= 3
    reports.append(dict(interval_semitones=gap, target_B_hz=freq, measured_B_hz=int(peak_hz), rest_peak=rest, residual_peak=error, samples=len(mix)))
print(json.dumps(reports, indent=2))
