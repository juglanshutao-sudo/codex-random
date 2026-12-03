"""Independent checks of population scoring and training-only selection."""
import json

import numpy as np
from scipy.linalg import solve_triangular
from sklearn import __version__ as sklearn_version
from sklearn.covariance import ledoit_wolf, oas

from shrinkage import GRID, analytic_weights, cv_scores, data_seed, draw, fit_sample, population, risk


def dense_cv(x):
    values = []
    for a in GRID:
        total = 0.
        for k in range(4):
            mask = np.arange(len(x))%4 == k
            s = x[~mask].T @ x[~mask]/(~mask).sum()
            cov = (1-a)*s+a*s.trace()/len(s)*np.eye(len(s))
            chol = np.linalg.cholesky(cov)
            whitened = solve_triangular(chol,x[mask].T,lower=True)
            total += 2*np.log(np.diag(chol)).sum()*mask.sum() + np.sum(whitened**2)
        values.append(total/(2*x.size))
    return values


def checks():
    p,n=5,47
    cov=population(p,"geometric")
    chol=np.linalg.cholesky(cov)
    x=draw(data_seed(394404,"gaussian","geometric",p,n,0),n,chol,"gaussian")
    sample=fit_sample(x)
    weights=analytic_weights(x,sample)
    ref=[f(x,assume_centered=True)[1] for f in (ledoit_wolf,oas)]
    alpha=.4
    matrix=(1-alpha)*x.T@x/n + alpha*np.trace(x.T@x/n)/p*np.eye(p)
    factor=np.linalg.cholesky(matrix)
    analytic=risk(sample,[alpha],cov)[1][0]
    out={}
    for law in ("gaussian","t6"):
        rng=data_seed(394404,law,"geometric",p,n,0,stream=1)
        y=draw(rng,160000,chol,law)
        actual=solve_triangular(factor,y.T,lower=True)
        correct=solve_triangular(chol,y.T,lower=True)
        ln_ratio=2*np.sum(np.log(np.diag(factor)/np.diag(chol)))
        losses=(ln_ratio+np.sum(actual**2-correct**2,axis=0))/(2*p)
        se=losses.std(ddof=1)/np.sqrt(len(y))
        out[law]={"rows":len(y),"independent_estimate":losses.mean(),"SE":se,
                  "z":(losses.mean()-analytic)/se}
    return {"scikit_learn":sklearn_version,"alpha":alpha,"analytic_score":analytic,"fresh_test":out,
            "alpha_LW_OAS":list(weights),"sklearn_LW_OAS":ref,"max_dense_CV_abs_error":
            max(abs(cv_scores(x)-dense_cv(x)))}


if __name__=="__main__":
    report=checks()
    print(json.dumps(report,indent=2))
    assert all(abs(row["z"])<=4 for row in report["fresh_test"].values())
    assert np.allclose(report["alpha_LW_OAS"],report["sklearn_LW_OAS"],rtol=1e-12)
    assert report["max_dense_CV_abs_error"]<1e-12
