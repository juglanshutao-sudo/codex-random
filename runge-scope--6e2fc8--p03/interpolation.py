"""Cardinal bases evaluated on one-dimensional real samples in [-1, 1]."""
from bisect import bisect_left
from decimal import Decimal, localcontext
from math import cos, fsum, isfinite, pi, prod, sin

FUNCTIONS = {
    'runge': lambda x: 1 / (1 + 25*x*x),
    'wave': lambda x: sin(8*x + 0.4),
    'cusp': abs,
    'affine': lambda x: 0.25 + 0.5*x,
    'hidden_peak': lambda x: max(0.0, 1.0 - abs(1000*x - 901)),
}


def nodes(layout, n):
    if not 3 <= n <= 49:
        raise ValueError('node count must be between 3 and 49')
    if layout == 'uniform':
        return [(2*i - n + 1) / (n - 1) for i in range(n)]
    if layout == 'lobatto':
        # Mirror the left half exactly, including the zero knot on odd meshes.
        half = [-cos(pi*i/(n-1)) for i in range(n//2)]
        return half + ([0.] if n % 2 else []) + [-v for v in reversed(half)]
    raise ValueError(f'unknown layout {layout}')


def decimal_fh_basis(xs, d):
    """Form 70-digit barycentric FH weights once for badly conditioned queries."""
    with localcontext() as ctx:
        ctx.prec = 70
        knots = list(map(Decimal.from_float, xs))
        weights = []
        for k, a in enumerate(knots):
            starts = range(max(0, k-d), min(k, len(knots)-1-d)+1)
            magnitude = sum(Decimal(1)/prod(abs(a-knots[j]) for j in range(i, i+d+1) if j != k) for i in starts)
            weights.append((-1)**k * magnitude)

    def evaluate(q):
        with localcontext() as ctx:
            ctx.prec = 70
            query = Decimal.from_float(q)
            terms = [w/(query-x) for w,x in zip(weights,knots)]
            denominator = sum(terms)
            return [float(v/denominator) for v in terms]
    return evaluate


def make_basis(xs, method, d=3, *, precision='auto'):
    n = len(xs)
    if precision not in ('auto','binary64'):
        raise ValueError('precision must be auto or binary64')
    precise_basis = None
    if n < 2 or any(not isfinite(v) for v in xs) or any(a >= b for a,b in zip(xs, xs[1:])):
        raise ValueError('need finite strictly increasing nodes')
    if method not in ('linear', 'polynomial', 'fh'):
        raise ValueError('unknown interpolation method')
    if method == 'fh' and not 0 <= d < n:
        raise ValueError('FH degree must be smaller than node count')
    if method == 'polynomial' or (method == 'fh' and d == n-1):
        # First barycentric formula. Prefix/suffix products exclude a knot
        # without forming near-zero quotients or a cancelling denominator.
        method = 'polynomial'
        weights = [1 / prod(a-b for j,b in enumerate(xs) if j != k) for k,a in enumerate(xs)]
    elif method == 'fh':
        weights = []
        for k,a in enumerate(xs):
            starts = range(max(0, k-d), min(k, n-1-d)+1)
            magnitude = fsum(1/prod(abs(a-xs[j]) for j in range(i, i+d+1) if j != k) for i in starts)
            weights.append((-1)**k * magnitude)
        scale = max(map(abs, weights))
        weights = [w/scale for w in weights]

    def basis(q):
        nonlocal precise_basis
        if not xs[0] <= q <= xs[-1]:
            raise ValueError('query outside sampling interval')
        right = bisect_left(xs, q)
        result = [0.0] * n
        if q == xs[right]:
            result[right] = 1.0
            return result
        if method == 'linear':
            span = xs[right] - xs[right-1]
            result[right-1] = (xs[right]-q)/span
            result[right] = (q-xs[right-1])/span
        elif method == 'polynomial':
            prefix, suffix = 1., 1.
            for i in range(n):
                result[i] = weights[i]*prefix
                prefix *= q-xs[i]
            for i in reversed(range(n)):
                result[i] *= suffix
                suffix *= q-xs[i]
        else:
            nearest = min(q-xs[right-1], xs[right]-q)
            scaled = [w*(nearest/(q-a)) for w,a in zip(weights,xs)]
            total = fsum(scaled)
            if precision == 'auto' and abs(total) <= 1e-6*fsum(map(abs,scaled)):
                if precise_basis is None:
                    precise_basis = decimal_fh_basis(xs, d)
                return precise_basis(q)
            result = [v/total for v in scaled]
        return result
    return basis


def dot(a, b):
    return fsum(x*y for x,y in zip(a,b,strict=True))


def decimal_reference(xs, ys, q, method, d=3):
    """70 decimal digits, direct local polynomial blending, exact binary64 inputs."""
    with localcontext() as ctx:
        ctx.prec = 70
        x = list(map(Decimal.from_float, xs))
        y = list(map(Decimal.from_float, ys))
        t = Decimal.from_float(q)
        if t in x:
            return y[x.index(t)]

        def newton(start, degree):
            coef = y[start:start+degree+1]
            for order in range(1,degree+1):
                for j in range(degree,order-1,-1):
                    coef[j] = (coef[j]-coef[j-1])/(x[start+j]-x[start+j-order])
            val = coef[-1]
            for j in reversed(range(degree)):
                val = coef[j] + (t-x[start+j])*val
            return val

        if method == 'linear':
            return newton(bisect_left(x,t)-1,1)
        if method == 'polynomial':
            return newton(0,len(xs)-1)
        numerator = denominator = Decimal(0)
        for i in range(len(xs)-d):
            blend = Decimal((-1)**i)/prod(t-v for v in x[i:i+d+1])
            numerator += blend * newton(i, d)
            denominator += blend
        return numerator/denominator
