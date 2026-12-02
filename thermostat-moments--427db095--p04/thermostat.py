"""Equilibrium second moments after a full BAOAB or ABOBA splitting step."""
import argparse
import hashlib
import itertools
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
import scipy
from scipy.linalg import solve_discrete_lyapunov
from scipy.stats import t


SCHEMES = ("BAOAB", "ABOBA")


def linear_step(scheme, step_frequency, damping):
    """One full step in Gibbs-standardized coordinates x=q/sq, y=p/sp."""
    d = step_frequency / 2
    a = math.exp(-damping)
    sigma = math.sqrt(-math.expm1(-2 * damping))
    matrices = {
        "A": np.array([[1., d], [0., 1.]]),
        "B": np.array([[1., 0.], [-d, 1.]]),
        "O": np.diag([1., a]),
    }
    transition = np.eye(2)
    noise = np.zeros(2)
    for op in scheme:
        transition = matrices[op] @ transition
        noise = matrices[op] @ noise
        if op == "O":
            noise[1] += sigma
    return transition, noise


def physical_step(scheme, q, p, z, h, mass, stiffness, decay, noise_sd):
    """Physical-unit substeps, implemented independently of the matrix builder."""
    if scheme == "BAOAB":
        p = p - (h * stiffness / 2) * q
        q = q + (h / (2 * mass)) * p
        p = decay * p + noise_sd * z
        q = q + (h / (2 * mass)) * p
        p = p - (h * stiffness / 2) * q
    else:
        q = q + (h / (2 * mass)) * p
        p = p - (h * stiffness / 2) * q
        p = decay * p + noise_sd * z
        p = p - (h * stiffness / 2) * q
        q = q + (h / (2 * mass)) * p
    return q, p


def rngs_for(params, seed, chains):
    # Label-based seeding preserves results when a scan axis is reordered.
    label = '|'.join(x.hex() if isinstance(x, float) else str(x) for x in params)
    digest = hashlib.sha256(label.encode()).digest()
    entropy = [seed, *np.frombuffer(digest[:16], dtype='<u4').tolist()]
    return [np.random.default_rng(s) for s in np.random.SeedSequence(entropy).spawn(chains)]


def confidence(chain_values):
    mean = np.mean(chain_values, axis=0)
    radius = t.ppf(.975, len(chain_values) - 1) * np.std(
        chain_values, axis=0, ddof=1) / math.sqrt(len(chain_values))
    return mean, np.array([mean - radius, mean + radius]).T


def simulate(scheme, mass, k, thermal, gamma, h, seed, chains, burn, steps):
    params = (scheme, float(mass), float(k), float(thermal), float(gamma), float(h))
    generators = rngs_for(params, seed, chains)
    q = np.zeros(chains)
    p = np.zeros(chains)
    sums = np.zeros((chains, 3))
    decay = math.exp(-gamma * h)
    noise_sd = math.sqrt(mass * thermal) * math.sqrt(-math.expm1(-2 * gamma * h))
    for start in range(0, burn + steps, 256):
        count = min(256, burn + steps - start)
        gaussians = np.array([g.standard_normal(count) for g in generators]).T
        for j, z in enumerate(gaussians):
            q, p = physical_step(scheme, q, p, z, h, mass, k, decay, noise_sd)
            if start + j >= burn:
                sums[:, 0] += q * q
                sums[:, 1] += p * p
                sums[:, 2] += q * p
    return sums / steps


def study(scheme, mass, k, thermal, gamma, h, seed, chains, burn, steps):
    if scheme not in SCHEMES:
        raise ValueError('unknown splitting scheme')
    if not all(math.isfinite(x) and x > 0 for x in (mass, k, thermal, gamma, h)):
        raise ValueError('mass, stiffness, kBT, friction and step must be finite and positive')
    if chains < 2 or steps < 1 or burn < 0 or seed < 0:
        raise ValueError('need chains >= 2, steps >= 1, burn >= 0 and seed >= 0')
    omega = math.sqrt(k) / math.sqrt(mass)
    r = h * omega
    qvar, pvar = thermal / k, mass * thermal
    if not all(math.isfinite(x) and x > 0 for x in (r, gamma*h, qvar, pvar)):
        raise ValueError('derived physical scales exceed floating point precision')
    row = dict(scheme=scheme, mass=mass, stiffness=k, kBT=thermal, friction=gamma, h=h,
               omega=omega, h_omega=r, gibbs_cov=[[qvar, 0.], [0., pvar]])
    if r > 1e50:
        raise ValueError('step frequency exceeds numerical range')
    A, b = linear_step(scheme, r, gamma*h)
    rho = float(max(abs(np.linalg.eigvals(A))))
    row['spectral_radius'] = rho
    if r >= 2:
        row['status'] = 'boundary' if r == 2 else 'unstable'
        return row
    if rho >= 1 or np.linalg.cond(np.eye(4) - np.kron(A, A)) > 1e12:
        row['status'] = 'unresolved_precision'
        return row
    noise_cov = np.outer(b, b)
    C = solve_discrete_lyapunov(A, noise_cov, method='direct')
    C = (C + C.T) / 2
    scales = np.sqrt([qvar, pvar])
    physical_cov = C * np.outer(scales, scales)
    row.update(status='stable', discrete_cov=physical_cov.tolist(),
               ratio_prediction=np.diag(C).tolist(),
               normalized_lyapunov_residual=float(np.linalg.norm(C - A @ C @ A.T - noise_cov)
                                                   / np.linalg.norm(C)))
    # With X0=0, the covariance deficit at B is A^B C (A^B)^T.
    propagator = np.linalg.matrix_power(A, burn)
    eig, vec = np.linalg.eigh(C)
    inv_sqrt = (vec * (1 / np.sqrt(eig))) @ vec.T
    debt = inv_sqrt @ propagator @ C @ propagator.T @ inv_sqrt
    row['burn_max_fractional_cov_deficit'] = float(max(np.linalg.eigvalsh(debt)))
    row['burn_adequate_1pct'] = row['burn_max_fractional_cov_deficit'] <= .01
    samples = simulate(scheme, mass, k, thermal, gamma, h, seed, chains, burn, steps)
    if not np.isfinite(samples).all():
        raise ValueError('trajectory exceeds floating point range; rescale the physical units')
    row['chain_moments_q2_p2_qp'] = samples.tolist()
    mean, ci = confidence(samples / [qvar, pvar, scales[0]*scales[1]])
    row['sample_normalized_q2_p2_qp'] = mean.tolist()
    row['sample_ci95_normalized_q2_p2_qp'] = ci.tolist()
    row['resolves_bias_q_p'] = [
        bool(row['burn_adequate_1pct'] and lo <= target <= hi and not lo <= 1 <= hi)
        for (lo, hi), target in zip(ci, np.diag(C))]
    return row


def axis(text):
    try:
        values = [float(piece) for piece in text.split(',')]
    except ValueError as exc:
        raise argparse.ArgumentTypeError('provide a comma-separated list of numbers') from exc
    if any(not math.isfinite(x) or x <= 0 for x in values):
        raise argparse.ArgumentTypeError('axis values must be finite and positive')
    return values


def save_report(path, report):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=path.parent, encoding='utf-8', delete=False) as f:
        tmp = f.name
    try:
        with open(tmp, 'w', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mass', type=float, default=1.)
    parser.add_argument('--kbt', type=float, default=1., help='thermal energy k_B T')
    parser.add_argument('--stiffness', type=axis, default=[1.], help='comma-separated spring constants')
    parser.add_argument('--gamma', type=axis, default=[1.], help='comma-separated damping rates')
    parser.add_argument('--dt', type=axis, default=[.1, 1., 1.99, 2., 2.1], help='comma-separated physical time steps')
    parser.add_argument('--scheme', choices=(*SCHEMES, 'both'), default='both')
    parser.add_argument('--chains', type=int, default=24)
    parser.add_argument('--steps', type=int, default=4096, help='recorded full steps per chain')
    parser.add_argument('--burn', type=int, default=1024, help='unrecorded steps from the zero state')
    parser.add_argument('--seed', type=int, default=42004)
    parser.add_argument('--out', type=Path, help='save machine-readable report and per-chain moments')
    args = parser.parse_args()
    schemes = SCHEMES if args.scheme == 'both' else [args.scheme]
    rows = []
    try:
        for scheme, k, gamma, h in itertools.product(schemes, args.stiffness, args.gamma, args.dt):
            rows.append(study(scheme, args.mass, k, args.kbt, gamma, h, args.seed,
                              args.chains, args.burn, args.steps))
        if args.out:
            metadata = dict(chains=args.chains, steps=args.steps, burn=args.burn, seed=args.seed,
                            phase='full step, after the final A or B', start='zero',
                            python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__)
            save_report(args.out, dict(metadata=metadata, cases=rows))
    except (ValueError, OverflowError, OSError, np.linalg.LinAlgError) as exc:
        parser.error(str(exc))
    print('scheme  k       gamma   h        hω       ρ        status        q²/G [95% CI]          p²/G [95% CI]         fixed(q,p)   burn')
    for row in rows:
        print(f"{row['scheme']}   {row['stiffness']:<7g} {row['friction']:<7g} {row['h']:<8g} "
              f"{row['h_omega']:<8g} {row['spectral_radius']:<8.5f} {row['status']:<13}", end='')
        if row['status'] == 'stable':
            for mean, (lo, hi) in zip(row['sample_normalized_q2_p2_qp'][:2], row['sample_ci95_normalized_q2_p2_qp']):
                print(f'{mean:.4f} [{lo:.4f},{hi:.4f}]  ', end='')
            print('({:.4g},{:.4g})  {}'.format(*row['ratio_prediction'], 'ok' if row['burn_adequate_1pct'] else 'short'), end='')
        print()


if __name__ == '__main__':
    main()
