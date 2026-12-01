"""One-dimensional, nondimensional enthalpy conduction and similarity references."""
import math
from dataclasses import dataclass

SQRT_PI = math.sqrt(math.pi)


def positive_root(residual):
    """Residual is increasing with a single positive zero; endpoints need no evaluation."""
    lo, hi = 0., 1.
    while residual(hi) < 0:
        hi *= 2
    for _ in range(72):
        mid = (lo + hi) / 2
        if residual(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def erfcx(x):
    """Scaled complementary error function for x >= 0, including far tails."""
    if x < 24:
        return math.exp(x*x) * math.erfc(x)
    # Alternating large-x expansion. First omitted term is < 1e-17 at x>=24.
    term = total = 1.
    for k in range(1, 9):
        term *= -(2*k-1) / (2*x*x)
        total += term
    return total / (SQRT_PI*x)


def tail_ratio(x, z):
    """erfc(x)/erfc(z) for x >= z >= 0, without underflow in the denominator."""
    return math.exp((z-x)*(z+x)) * (erfcx(x)/erfcx(z))


@dataclass(frozen=True)
class Similarity:
    ste: float
    width: float
    b: float
    d: float

    @classmethod
    def solve(cls, ste, width):
        if not (.01 <= ste <= 10 and (width == 0 or 1e-7 <= width <= .95)):
            raise ValueError("use Ste in [0.01, 10] and width 0 or [1e-7, 0.95]")
        if not width:
            b = positive_root(lambda x: SQRT_PI*x*math.exp(x*x)*math.erf(x)-ste)
            return cls(ste, width, b, 0.)
        d = width / (width + 1/ste)
        root_d = math.sqrt(d)
        def mismatch(x):
            return (width/root_d*math.erf(x)
                    - (1-width)*math.exp(-x*x)*erfcx(x/root_d))
        return cls(ste, width, positive_root(mismatch), d)

    def state(self, x, t):
        eta = x / (2*math.sqrt(t))
        if eta < self.b:
            return 1-(1-self.width)*math.erf(eta)/math.erf(self.b), 1.
        if self.width == 0:
            return 0., 0.
        root_d = math.sqrt(self.d)
        fraction = tail_ratio(eta/root_d, self.b/root_d)
        return self.width*fraction, fraction

    def fronts(self, t):
        """Melted-volume and interpolated-half-fraction continuum positions."""
        if self.width == 0:
            front = 2*self.b*math.sqrt(t)
            return front, front
        z = self.b / math.sqrt(self.d)
        # Find the positive increment from z to the half-fraction point.
        offset = positive_root(lambda u: .5-tail_ratio(z+u, z))
        scale = 2*math.sqrt(self.d*t)
        return scale/(SQRT_PI*erfcx(z)), scale*(z+offset)

    def wall_energy(self, t):
        return 2*(1-self.width)*math.sqrt(t)/(SQRT_PI*math.erf(self.b))


def constitutive(h, latent, width):
    """Invert H=T+latent*f, including the sharp latent plateau."""
    fraction = max(0., min(1., h/(latent+width)))
    return h-latent*fraction, fraction


def half_front(fraction, dx):
    """Linearly interpolate cell centres, including the fully liquid hot wall."""
    left_x, left_f = 0., 1.
    for i, right_f in enumerate(fraction):
        right_x = (i+.5)*dx
        if right_f <= .5:
            return left_x + (right_x-left_x)*(left_f-.5)/(left_f-right_f)
        left_x, left_f = right_x, right_f
    raise ValueError("half-fraction front left the sampled cells; extend the domain")


def simulate(ste, width, n, length, fourier, times):
    regular = Similarity.solve(ste, width)
    sharp = regular if width == 0 else Similarity.solve(ste, 0.)
    if not isinstance(n, int) or not 4 <= n <= 10000:
        raise ValueError("use 4 to 10000 cells")
    if not (math.isfinite(length) and length > 0 and 0 < fourier <= 1/3):
        raise ValueError("length must be positive/finite and 0 < Fourier number <= 1/3")
    if not times or any(not math.isfinite(t) or t <= 0 for t in times):
        raise ValueError("sample times must be positive and finite")
    if list(times) != sorted(set(times)):
        raise ValueError("sample times must be strictly increasing")
    if sharp.fronts(times[-1])[0] >= length:
        raise ValueError("sharp reference has reached the far wall; extend the domain")
    dx = length/n
    dt_max = fourier*dx*dx
    if dt_max == 0 or times[-1] / dt_max * n > 100_000_000:
        raise ValueError("case exceeds 100 million cell updates; reduce time or cell count")
    latent = 1/ste
    enthalpy = [0.]*n
    temp = [0.]*n
    # Zero normal flux at the right face. Boundary flux is evaluated at the old time.
    time, wall_input, steps = 0., 0., 0
    snapshots = []
    for endpoint in times:
        count = max(1, math.ceil((endpoint-time)/dt_max))
        dt = (endpoint-time)/count
        fourier_step = dt/(dx*dx)
        for _ in range(count):
            incoming = 2*(1.-temp[0])
            wall_input += dt/dx*incoming
            for i in range(n-1):
                outgoing = temp[i]-temp[i+1]
                enthalpy[i] += fourier_step*(incoming-outgoing)
                incoming = outgoing
            enthalpy[-1] += fourier_step*incoming
            # Evaluate temperatures after every cell has used the old flux field.
            # The algebraic piecewise form avoids cancellation on the sharp plateau.
            temp = [h if h < 0 else h*regular.d if h <= latent+width else h-latent
                    for h in enthalpy]
        time = endpoint
        steps += count
        fractions = [min(1., max(0., h/(latent+width))) for h in enthalpy]
        vol = math.fsum(fractions)*dx
        half = half_front(fractions, dx)
        v_ref, h_ref = regular.fronts(time)
        exact = sharp.fronts(time)[0]
        stored = math.fsum(enthalpy)*dx
        metrics = dict(ste=ste, width=width, cells=n, length=length, dx=dx,
                       fourier=fourier, time=time, steps=steps, sharp_front=exact,
                       volume=vol, half=half, regular_volume=v_ref, regular_half=h_ref)
        for key, observed, ref in (("volume", vol, v_ref), ("half", half, h_ref)):
            metrics[key+"_model_bias"] = ref-exact
            metrics[key+"_grid_error"] = observed-ref
            metrics[key+"_total_error"] = observed-exact
        metrics.update(stored_energy=stored, wall_input=wall_input,
                       balance_residual=stored-wall_input, exact_wall_input=regular.wall_energy(time),
                       far_reference_T=regular.state(length, time)[0])
        snapshots.append((metrics, list(temp), fractions, list(enthalpy)))
    return snapshots
