"""Hand quadrature, a symmetric nonidentifiability example, and an ordinary constant field."""
import numpy as np

angles = np.arange(4)
step = np.deg2rad(102)
truth = np.array([-3.13, -0.3, 0.5, 3.13])
frames = 0.5 + 0.3*np.cos(truth[:, None] + angles*np.pi/2)
quad = np.arctan2(frames[:, 3]-frames[:, 1], frames[:, 0]-frames[:, 2])
err = np.max(np.abs(np.angle(np.exp(1j*(quad-truth)))))
print(f"quadrature max circular error: {err:.4g} rad")
assert err < 1e-12
grid = np.linspace(60, 120, 601)
for name, phase in [('symmetric', -1.5*step), ('ordinary', 0.4)]:
    exposures = 0.5 + 0.3*np.cos(phase + angles*step)
    losses = []
    for degrees in grid:
        t = angles*np.deg2rad(degrees)
        x = np.column_stack([np.ones(4), np.cos(t), np.sin(t)])
        residual = exposures-x@np.linalg.lstsq(x, exposures, rcond=None)[0]
        losses.append(np.linalg.norm(residual))
    print(f"{name}: raw={exposures.tolist()} norm_range=[{min(losses):.3g}, {max(losses):.3g}]")
    if name == 'symmetric':
        assert max(losses) < 1e-12
    else:
        recovered = grid[np.argmin(losses)]
        print(f"ordinary: direct least-squares minimizer = {recovered:.1f} deg")
        assert abs(recovered-102) < 0.05
