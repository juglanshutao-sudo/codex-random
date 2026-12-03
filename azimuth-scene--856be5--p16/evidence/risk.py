"""Standalone V0 experiment. Run from any directory."""
import numpy as np

source = np.array([0.25, 0.5, -0.6, 0.1, 0.2, 0.7, 0.8, -0.4])
h355 = np.array([[0, .6], [.5, -.2], [-.2, 0], [0, .3], [.12, 0]])
h1 = np.array([[.2, 0], [.5, 0], [0, .3], [0, 0], [0, 0]])
total = len(source) + len(h355) - 1
angles = np.clip(np.arange(total) / 4, 0, 2) + 359
weight = (angles - 355) / 6
direct = np.zeros((total, 2))
for n in range(total):
    kernel = (1-weight[n])*h355 + weight[n]*h1
    for k in range(len(kernel)):
        if 0 <= n-k < len(source):
            direct[n] += source[n-k] * kernel[k]

def candidate(block, preserve):
    audio = np.pad(source, (0, len(h355)-1))
    tail = np.zeros(len(h355)-1)
    parts = []
    for i in range(0, total, block):
        history = np.concatenate((tail, audio[i:i+block]))
        def filter_pair(h):
            return np.stack([np.convolve(history, channel, 'valid') for channel in h.T], axis=-1)
        w = weight[i:i+block, None]
        parts.append((1-w)*filter_pair(h355) + w*filter_pair(h1))
        if preserve:
            tail = history[-len(tail):]
    return np.concatenate(parts)

for size in (1, 4, 11):
    delta = np.max(abs(candidate(size, True)-direct))
    print(f"frames={total} block={size} direct_max_abs={delta:.3g}")
    assert delta < 1e-12
delta = np.max(abs(candidate(4, False)-direct))
print(f"reset_history_control_max_abs={delta:.6f}")
assert delta > 1e-3
