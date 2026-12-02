"""Finite categorical couplings with exact marginals and payoff moments."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction


def numbers(values, key, size):
    if not isinstance(values, list) or len(values) != size:
        raise ValueError(f'{key} must have one entry per label')
    result = []
    for v in values:
        if isinstance(v, bool) or not isinstance(v, (int, str, Decimal, Fraction)):
            raise ValueError(f'{key} entries must be finite numbers or fraction strings')
        try:
            result.append(Fraction(v))
        except (ValueError, ZeroDivisionError, OverflowError) as e:
            raise ValueError(f'{key} has an invalid rational number') from e
    return tuple(result)


def normalize(weights, key):
    total = sum(weights)
    if min(weights) < 0 or total <= 0:
        raise ValueError(f'{key} needs nonnegative weights with positive total')
    return tuple(w / total for w in weights)


@dataclass(frozen=True)
class Case:
    name: str
    labels: tuple
    p: tuple
    q: tuple
    payoff: tuple

    @classmethod
    def from_dict(cls, row):
        if not isinstance(row, dict) or not isinstance(row.get('name'), str) or not row['name'].strip():
            raise ValueError('each case needs a nonempty name')
        labels = row.get('labels')
        if not isinstance(labels, list) or not labels or not all(isinstance(s, str) and s.strip() for s in labels):
            raise ValueError('labels must be a nonempty list of nonempty strings')
        if len(set(labels)) != len(labels):
            raise ValueError('labels must be unique')
        p = normalize(numbers(row.get('p'), 'p', len(labels)), 'p')
        q = normalize(numbers(row.get('q'), 'q', len(labels)), 'q')
        scores = numbers(row.get('payoff'), 'payoff', len(labels))
        return cls(row['name'], tuple(labels), p, q, scores)

    def export(self):
        return dict(name=self.name, labels=self.labels, p=list(map(str,self.p)),
                    q=list(map(str,self.q)), payoff=list(map(str,self.payoff)))


def quantile_table(case, order):
    """Sweep positive-probability intervals in a common order on [0,1)."""
    k = len(order)
    joint = [[Fraction(0) for _ in order] for _ in order]
    p = list(case.p)
    q = list(case.q)
    x = y = 0
    while x < k and y < k:
        i, j = order[x], order[y]
        mass = min(p[i], q[j])
        joint[i][j] += mass
        p[i] -= mass
        q[j] -= mass
        if p[i] == 0:
            x += 1
        if q[j] == 0:
            y += 1
    return joint


def couplings(case):
    p, q = case.p, case.q
    common = [min(a,b) for a,b in zip(p,q)]
    residual = 1 - sum(common)
    order = range(len(p))
    maxi = [[common[i] if i == j else Fraction(0) for j in order] for i in order]
    if residual:
        for i in order:
            for j in order:
                maxi[i][j] += (p[i]-common[i]) * (q[j]-common[j]) / residual
    return {
        'independent': [[a*b for b in q] for a in p],
        'maximal': maxi,
        'label-cdf': quantile_table(case, order),
        'payoff-cdf': quantile_table(case, sorted(order, key=case.payoff.__getitem__)),
    }


def metrics(case, joint):
    f = case.payoff
    xbar = sum(w*s for w,s in zip(case.p,f))
    ybar = sum(w*s for w,s in zip(case.q,f))
    mean = xbar-ybar
    variance = covariance = agreement = Fraction(0)
    for i,row in enumerate(joint):
        for j,w in enumerate(row):
            variance += w * (f[i]-f[j]-mean)**2
            covariance += w * (f[i]-xbar) * (f[j]-ybar)
            if i == j:
                agreement += w
    return dict(mean=mean, variance=variance, covariance=covariance, agreement=agreement)


def describe(case):
    methods = {}
    for name, joint in couplings(case).items():
        m = metrics(case,joint)
        methods[name] = {key:str(value) for key,value in m.items()}
        methods[name]['joint'] = [list(map(str,row)) for row in joint]
    return {'input':case.export(),'methods':methods}
