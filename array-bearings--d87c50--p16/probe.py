"""First physical checks for the steering convention."""
import numpy as np
from model import arrival_offsets, synthesize, scan

pos = [[0., 0.], [.04, 0.]]
fs, speed, n = 8000, 343, 800
tone = [(1000, 1., 0.)]
p = synthesize(pos, 0, speed, fs, n, tone)
phase = np.angle(np.fft.rfft(p)[1, 100] / np.fft.rfft(p)[0, 100])
expected_lead = .04 / speed
np.testing.assert_allclose(phase, 2 * np.pi * 1000 * expected_lead, atol=1e-12)
np.testing.assert_allclose(arrival_offsets(pos, 0, speed)[0, 1], -expected_lead)
np.testing.assert_allclose(scan(p, pos, [0., 180.], speed, fs)[0], .5, atol=1e-12)
for mirrored in [55, 90, 155]:
    np.testing.assert_allclose(synthesize(pos, mirrored, speed, fs, n, tone),
                               synthesize(pos, -mirrored, speed, fs, n, tone))
print(f"Second microphone leads by {expected_lead*fs:.8f} samples.")
print(f"FFT phase at 1000 Hz: +{phase:.8f} rad. Aligned mean power: 0.5.")
print("Three mirrored pairs have identical multichannel samples.")
