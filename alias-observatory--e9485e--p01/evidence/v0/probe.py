"""Small pre-development calculation for the identifiability of nightly aliases."""
import numpy as np

freqs = (0.22, 0.78)
n = 18
sigma = .55


def basis(t, f):
    t = np.asarray(t)
    return np.column_stack((np.ones(t.size), np.cos(2*np.pi*f*t), np.sin(2*np.pi*f*t)))


def one(seed, width):
    rng = np.random.default_rng(seed)
    truth = seed % 2
    phase = rng.uniform(0, 2*np.pi)
    coeff = np.array([.3, np.cos(phase), np.sin(phase)])
    t0 = np.arange(n) + rng.uniform(-.008, .008, n)
    y0 = basis(t0, freqs[truth]) @ coeff + sigma*rng.standard_normal(n)
    offsets = np.linspace(-width, width, 17) if width else np.array([0.0])
    potential_noise = rng.standard_normal((2, len(offsets)))
    rng_idx = rng.integers(len(offsets), size=2)
    outcome = {}
    for strategy in ('design', 'random', 'center', 'alternating_edges'):
        t, y = t0.copy(), y0.copy()
        for night in range(2):
            slots = n + night + offsets
            mu, var = [], []
            for f in freqs:
                x, xs = basis(t,f), basis(slots,f)
                coef = np.linalg.lstsq(x,y,rcond=None)[0]
                mu.append(xs @ coef)
                var.append(sigma**2 * np.sum((xs@np.linalg.inv(x.T@x))*xs,axis=1))
            ix = {'design':np.argmax((mu[0]-mu[1])**2/(sigma**2+var[0]+var[1])),
                  'random':rng_idx[night], 'center':len(slots)//2,
                  'alternating_edges': 0 if night == 0 else len(slots)-1}[strategy]
            value = (basis([slots[ix]],freqs[truth]) @ coeff).item() + sigma*potential_noise[night,ix]
            t, y = np.append(t, slots[ix]), np.append(y, value)
        errors = []
        for f in freqs:
            x = basis(t,f)
            errors.append(np.linalg.norm(y - x @ np.linalg.lstsq(x,y,rcond=None)[0]))
        outcome[strategy] = int(np.argmin(errors)==truth)
    return outcome


if __name__ == '__main__':
    for w in (.17,.0):
        data = [one(s,w) for s in range(1200,1240)]
        print(w,{k:sum(row[k] for row in data) for k in data[0]},
              'design vs random discordant',
              sum(x['design']>x['random'] for x in data),sum(x['design']<x['random'] for x in data))
