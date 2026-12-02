"""Early-reflection simulation and spatial FIR equalization. Distances in metres."""
from dataclasses import dataclass
from itertools import product
import numpy as np

FS = 8000
SOUND_SPEED = 343.0
DIRECT = 10
LATENCY = 16
TAPS = 64
RIDGE = 0.02
REFLECTIONS = (0.35, 0.65, 0.85)
RADIUS = (0.10, 0.40)
HALFWIDTH = 8
OFFSETS = np.arange(-HALFWIDTH, HALFWIDTH + 1)
WINDOW = np.kaiser(len(OFFSETS), 7.5)
ORDERS = np.array([v for v in product(range(-2, 3), repeat=3) if sum(map(abs, v)) <= 2])


@dataclass
class Room:
    size: np.ndarray
    source: np.ndarray
    seat: np.ndarray

    @classmethod
    def sample(cls, seed):
        rng = np.random.default_rng(seed)
        size = rng.uniform([4.5, 3.8, 2.5], [8., 6., 3.7])
        source = size * rng.uniform([.13, .25, .31], [.30, .75, .49])
        seat = size * rng.uniform([.52, .30, .32], [.76, .70, .52])
        return cls(size, source, seat)

    def paths(self, point):
        """Unfold a shoebox. Manhattan order counts specular reflections."""
        mirror = np.where(ORDERS % 2, self.size - self.source, self.source)
        images = ORDERS * self.size + mirror
        distance = np.linalg.norm(images - point, axis=1)
        direct = np.linalg.norm(self.source - point)
        delay = DIRECT + (distance - direct) * FS / SOUND_SPEED
        return delay, direct / distance, np.abs(ORDERS).sum(axis=1)

    def response(self, point, reflection):
        delay, spreading, order = self.paths(point)
        centres = np.floor(delay + .5).astype(int)
        indices = centres[:, None] + OFFSETS
        kernel = np.sinc(indices - delay[:, None]) * WINDOW
        kernel /= kernel.sum(axis=1, keepdims=True)
        amplitude = spreading * reflection ** order
        return np.bincount(indices.ravel(), (amplitude[:, None] * kernel).ravel())


def locations(room):
    train = [(0., 0.), (.2, 0.), (-.2, 0.), (0., .2), (0., -.2)]
    for i, (dx, dy) in enumerate(train):
        yield "center" if not i else "calibration", i, dx, dy, room.seat + [dx, dy, 0.]
    for radius in RADIUS:
        for i in range(8):
            angle = (i + .5) * np.pi / 4
            dx, dy = radius * np.cos(angle), radius * np.sin(angle)
            yield f"ring-{radius:.2f}", i, dx, dy, room.seat + [dx, dy, 0.]


def fit(responses, taps=TAPS, delay=DIRECT + LATENCY, ridge=RIDGE):
    """Minimize mean full linear convolution residual plus ridge * ||g||²."""
    if taps < 1 or delay < 0 or ridge <= 0 or not responses:
        raise ValueError("positive taps and ridge, nonnegative delay and nonempty measurements required")
    column = np.zeros(taps)
    rhs = np.zeros(taps)
    lag = delay - np.arange(taps)
    for h in responses:
        ac = np.correlate(h, h, "full")[len(h)-1:]
        n = min(taps, len(ac))
        column[:n] += ac[:n]
        ok = (lag >= 0) & (lag < len(h))
        rhs[ok] += h[lag[ok]]
    column[0] += len(responses) * ridge
    indices = np.arange(taps)
    gram = column[np.abs(indices[:, None] - indices)]
    return np.linalg.solve(gram, rhs)


def identity():
    g = np.zeros(TAPS)
    g[LATENCY] = 1.
    return g


def score(h, g):
    y = np.convolve(h, g)
    # Unit impulse target after latency; its squared norm equals one.
    residual = y.copy()
    residual[DIRECT + LATENCY] -= 1.
    spec = np.abs(np.fft.rfft(y, 2048))
    freq = np.fft.rfftfreq(2048, 1/FS)
    db = 20 * np.log10(np.maximum(spec, 1.e-8))
    def rms(lo, hi):
        return np.sqrt(np.mean(db[(freq >= lo) & (freq < hi)] ** 2))
    return dict(error=float(residual @ residual),
                low_db=rms(125, 500), mid_db=rms(500, 1500), high_db=rms(1500, 3500))
