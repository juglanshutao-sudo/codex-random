"""V0: fit paired nightly aliases directly using independent dense least squares."""
import numpy as np

rng = np.random.default_rng(19)
nights = np.sort(rng.choice(30, 20, replace=False))
offsets = rng.uniform(-1, 1, 20)
noise = rng.normal(0, .35, 20)
for jitter in (0., .03, .30):
    t = nights + jitter * offsets
    signal = 5 + np.sin(2 * np.pi * .712 * t + .38) + noise
    residuals = []
    for f in (.712, 1.712):
        angle = 2 * np.pi * f * t
        design = np.column_stack([np.ones(len(t)), np.cos(angle), np.sin(angle)])
        beta = np.linalg.lstsq(design, signal, rcond=None)[0]
        residuals.append(np.linalg.norm(signal - design @ beta)**2)
    print(f'{jitter:.2f},{residuals[0]:.9f},{residuals[1]:.9f},{residuals[1]-residuals[0]:.9f}')
