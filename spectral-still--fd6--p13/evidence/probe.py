"""V0: does an adjacent-frame phase increment recover an off-bin oscillator?"""
import json
import numpy as np

rate, size, hop, target = 16000, 1024, 256, 443.2
t = np.arange(size + hop) / rate
x = np.cos(2 * np.pi * target * t + 0.33)
w = np.hanning(size + 1)[:-1]
a = np.fft.rfft(x[:size] * w)
b = np.fft.rfft(x[hop:] * w)
k = int(np.argmax(abs(a)))
nominal = 2 * np.pi * k * hop / size
residual = np.angle(b[k] * np.conj(a[k]) * np.exp(-1j * nominal))
measured = (nominal + residual) * rate / (2 * np.pi * hop)
result = dict(rate=rate, fft=size, hop=hop, input_hz=target, peak_bin=k,
              bin_center_hz=k*rate/size, phase_estimate_hz=measured,
              tolerance_hz=.02, passed=bool(abs(measured-target)<.02))
print(json.dumps(result, indent=2))
assert result["passed"]
