"""Known-mean covariance shrinkage along a spherical target path."""
from dataclasses import dataclass
import numpy as np

GRID = np.linspace(0., 1., 21)
METHODS = ("sample", "identity", "LW", "OAS", "CV")
SPECTRA = ("sphere", "weak", "spike", "block", "geometric")
LAWS = ("gaussian", "t6")


def population(p, spectrum):
    if spectrum not in SPECTRA or p < 2:
        raise ValueError("unknown spectrum or dimension < 2")
    vals = np.ones(p)
    if spectrum == "weak":
        vals[0] = 2
    if spectrum == "spike":
        vals[0] = 12
    if spectrum == "geometric":
        vals = np.geomspace(32., 1., p)
    cov = np.diag(vals)
    if spectrum == "block":
        blocks = np.arange(p) // 8
        cov = .35*np.eye(p) + .65*(blocks[:, None] == blocks)
    return cov * (p / np.trace(cov))


def draw(rng, n, chol, law):
    if law not in LAWS or n < 1:
        raise ValueError("unknown law or nonpositive sample size")
    x = rng.standard_normal((n, len(chol))) @ chol.T
    if law == "t6":
        x *= np.sqrt(4. / rng.chisquare(6, n))[:, None]
    return x


@dataclass
class Sample:
    eig: np.ndarray
    axes: np.ndarray
    alpha0: str

    def path(self, alpha):
        a = np.atleast_1d(np.asarray(alpha, dtype=float))
        if a.ndim != 1 or not np.all(np.isfinite(a) & (a >= 0) & (a <= 1)):
            raise ValueError("alpha must be finite and between zero and one")
        return (1-a[:, None])*self.eig + a[:, None]*self.eig.mean()

    def invalid(self, vals, alpha):
        return np.any(vals <= 0, axis=1) | ((np.asarray(alpha) == 0) & (self.alpha0 != "ok"))


def fit_sample(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or not x.size or not np.isfinite(x).all():
        raise ValueError("expected nonempty finite row-by-feature matrix")
    n, p = x.shape
    _, s, v = np.linalg.svd(x, full_matrices=n < p)
    if s[0] == 0:
        raise ValueError("zero data scale gives no positive-definite target")
    eig = np.zeros(p)
    eig[:len(s)] = (s / np.sqrt(n))**2
    status = "structural" if n < p else "ok"
    if n >= p and s[-1] <= np.finfo(float).eps * max(n, p) * s[0]:
        status = "numerical"
    return Sample(eig, v.T, status)


def risk(sample, alpha, cov):
    v = sample.axes
    d = np.sum(v*(cov @ v), axis=0)
    norm2 = np.sum(cov**2)
    vals = sample.path(alpha)
    fro = (np.sum(vals**2 - 2*vals*d, axis=1) + norm2) / norm2
    bad = sample.invalid(vals, alpha)
    score = np.full(len(vals), np.inf)
    good = vals[~bad]
    score[~bad] = (np.sum(np.log(good) + d/good - 1, axis=1)
                   - np.linalg.slogdet(cov)[1]) / (2*len(d))
    return np.maximum(fro, 0.), np.maximum(score, 0.)


def analytic_weights(x, sample):
    n, p = x.shape
    tr = sample.eig.sum()
    tr2 = sample.eig @ sample.eig
    delta = tr2 - tr**2/p
    if delta <= np.finfo(float).eps*tr2:
        return 1., 1.
    norms = np.sum(x*x, axis=1)
    lw = (np.mean(norms**2)-tr2)/(n*delta)
    oas = (tr2+tr**2)/((n+1)*delta)
    return float(np.clip(lw, 0., 1.)), float(np.clip(oas, 0., 1.))


def cv_scores(x, folds=4, *, return_ranks=False):
    """Acquires neither test data nor population values. Returns row-weighted NLL."""
    if isinstance(folds, bool) or not isinstance(folds, (int,np.integer)) or not 2 <= folds <= len(x):
        raise ValueError("folds must be an integer in [2,n]")
    total = np.zeros(len(GRID))
    statuses = []
    groups = np.arange(len(x)) % folds
    for k in range(folds):
        hold = groups == k
        fold = fit_sample(x[~hold])
        statuses.append(fold.alpha0)
        total_sq = np.sum((x[hold] @ fold.axes)**2, axis=0)
        vals = fold.path(GRID)
        good = ~fold.invalid(vals, GRID)
        total[~good] = np.inf
        total[good] += np.sum(np.count_nonzero(hold)*np.log(vals[good]) + total_sq/vals[good], axis=1)
    scores = total / (2 * x.size)
    return (scores, statuses) if return_ranks else scores


def evaluate(x, cov, *, return_fold_ranks=False):
    """Methods are selected before the population covariance is accessed."""
    full = fit_sample(x)
    lw, oas = analytic_weights(x, full)
    cv, fold_ranks = cv_scores(x, return_ranks=True)
    weights = [0., 1., lw, oas, GRID[np.argmin(cv)]]
    fro, score = risk(full, np.r_[weights, GRID], cov)
    result = np.array(weights), fro[:5], score[:5], fro[5:], score[5:], cv, full.alpha0
    return (*result, fold_ranks) if return_fold_ranks else result


def data_seed(base, law, spec, p, n, repeat, stream=0):
    return np.random.default_rng(np.random.SeedSequence(
        [base, LAWS.index(law), SPECTRA.index(spec), p, n, repeat, stream]))
