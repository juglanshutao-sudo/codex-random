"""Run from the archived clock project."""
from pathlib import Path
from fractions import Fraction
import itertools, json, statistics, sys
import numpy as np
sys.path.insert(0, str(Path.cwd()))
import run

cfg = json.loads(Path('examples/bench.json').read_text())
report = json.loads(Path('replay.json').read_text())
rng = np.random.default_rng(41733)
for name, load in cfg['scenarios'].items():
    sigma = np.array(cfg['sigma'])
    cov = np.diag(sigma**2) + np.outer(load, load)
    u, v = np.array([1,-1,0]), np.array([1,0,-1])
    p, q, h = u@cov@u, v@cov@v, u@cov@v
    tau = cov[0,0]
    analytic = (p*q+h*h-2*p*p)/95 + (h-tau)**2 - (p-tau)**2
    saved = next(r['clocks']['A'] for r in report['results'] if r['n']==96 and r['scenario']==name)
    assert np.isclose(analytic, saved['analytic']['hat_mse']-saved['analytic']['base_mse'])
    losses = []
    for _ in range(20):
        x = rng.multivariate_normal(np.zeros(3),cov,(1000,96))
        a,b = x@u, x@v
        hat = ((a-a.mean(1,keepdims=True))*(b-b.mean(1,keepdims=True))).sum(1)/95
        losses.extend((hat-tau)**2-(a.var(1,ddof=1)-tau)**2)
    mean, se = np.mean(losses), np.std(losses,ddof=1)/np.sqrt(len(losses))
    assert abs(mean-analytic)<4*se
    print(name, 'empirical', saved['loss_delta'], 'analytic', analytic, 'alternate 20000 trials mean/se', mean, se)
w=report['identifiability']
for i,j in itertools.combinations(range(3),2):
    assert [a-b for a,b in zip(w['world_1'][i],w['world_1'][j])]==[a-b for a,b in zip(w['world_2'][i],w['world_2'][j])]
for key, target in [('world_1',Fraction(8,7)),('world_2',Fraction(40,7))]:
    assert all(statistics.variance(map(Fraction, col))==target for col in w[key])
print('All 24 pair readings identical; exact variances 8/7 and 40/7.')
config = dict(cfg, sigma=[.001, 1000000, 0], scenarios={'independent':[0,0,0]}, lengths=[96], repeats=2)
result = run.experiment(config)['results'][0]['clocks']['A']['analytic']
print('Scale stress:', result, 'independent expected covariance', .001**2)
