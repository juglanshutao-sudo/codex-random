"""Optional check against hmmlearn 0.3.3 over the held-out compressor shift."""
from pathlib import Path

import hmmlearn
from hmmlearn.hmm import GaussianHMM as Reference
import numpy as np

from engine import infer, viterbi
from records import observations, read_model

ROOT = Path(__file__).resolve().parent
model, _ = read_model(ROOT/'evidence/demo/model.json')
ref = Reference(n_components=len(model.mean), covariance_type='diag', implementation='log')
ref.startprob_ = model.initial
ref.transmat_ = model.transition
ref.means_ = model.mean[:,None]
ref.covars_ = model.variance[:,None]
x = np.array(next(iter(observations(ROOT/'examples/compressor-holdout.csv').values()))[1])
ref_score, ref_post = ref.score_samples(x[:,None])
ref_path = ref.predict(x[:,None])
score, post, _ = infer(model,x)
path = viterbi(model,x)
print(f'hmmlearn {hmmlearn.__version__} | n={len(x)} | K={len(model.mean)}')
print(f'absolute log density difference: {abs(score-ref_score):.3g}')
print(f'maximum marginal difference: {np.max(abs(post-ref_post)):.3g}')
print(f'Viterbi disagreements: {np.sum(path!=ref_path)}')
np.testing.assert_allclose(score,ref_score,atol=1e-9,rtol=0)
np.testing.assert_allclose(post,ref_post,atol=1e-9,rtol=0)
np.testing.assert_array_equal(path,ref_path)
