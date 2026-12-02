"""Small correspondence and identity experiment, independent of the film renderer."""
import numpy as np
rng = np.random.default_rng(41)
u = np.sort(rng.uniform(0, 1, 3000))
x = 12 + 205 * u
start = np.column_stack((x, 77 + 12 * np.sin(9 * u)))
end = np.column_stack((x + 12, 65 + 40 * ((u > .55) & ((u * 10 % 1) < .6))))
ids = np.arange(len(x))
def run(name, destination, new_ids):
    frames = [start + (destination - start) * (3*t*t-2*t*t*t) for t in np.linspace(0, 1, 13)]
    step = float(np.linalg.norm(np.diff(frames, axis=0), axis=2).max())
    moved = np.mean(np.linalg.norm(frames[6] - start, axis=1) > 1)
    same = len(np.intersect1d(ids, new_ids))
    passed = same == len(ids) and moved > .5 and step < 256 * .12
    print(f'{name}: IDs={same}/3000 moved_mid={moved:.3f} max_step_px={step:.2f} pass={passed}')
    return passed
assert run('transport', end, ids)
assert not run('reborn', end, ids + 3000)
assert not run('shuffled one-step wipe', end[rng.permutation(len(x))] + [200, 0], ids)
