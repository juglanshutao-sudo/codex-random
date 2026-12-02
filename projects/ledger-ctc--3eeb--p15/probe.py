"""Reproduce the early exhaustive and waveform feasibility probes."""
from collections import defaultdict
from itertools import product
import json
import math
import numpy as np
from ctc import collapse, prefix_beam
from tones import LABELS, features, synthesize, train


def run():
    generator = np.random.default_rng(982)
    max_error = 0.
    for frames in range(1, 7):
        matrix = generator.dirichlet([1, 1, 1], size=frames)
        exact = defaultdict(float)
        for path in product(range(3), repeat=frames):
            exact[collapse(path)] += math.prod(matrix[t, c] for t, c in enumerate(path))
        decoded = dict(prefix_beam(matrix, width=2048))
        assert decoded.keys() == exact.keys()
        max_error = max(max_error, max(abs(math.exp(decoded[key]) - p) for key, p in exact.items()))
    model = train()
    rows = []
    for seed in (104100, 104101, 104102):
        wav, truth = synthesize('CCDAGE', seed)
        posterior = model.posteriors(features(wav))
        top = prefix_beam(posterior)[0][0]
        rows.append(dict(seed=seed, frame_accuracy=float(np.mean(posterior.argmax(1) == truth)),
                         expected='CCDAGE', top=''.join(LABELS[c] for c in top)))
    return dict(paths_checked=sum(3**n for n in range(1, 7)), max_absolute_mass_error=max_error,
                small_matrices_seed=982, train_seed=18371, repeat_trials=rows)

if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
