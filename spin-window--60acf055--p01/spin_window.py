"""Exact finite-time analysis of single-site updates on a zero-field Ising ring."""
import argparse
import csv
import gzip
import io
import json
import math
from contextlib import ExitStack
from itertools import product
from pathlib import Path

KERNELS = ("metropolis", "heatbath")
KEYS = ("length", "beta_j", "initial", "kernel")
MEASURES = ("energy_bias", "magnetization_bias", "tv")
READINGS = ("energy", "magnetization", *MEASURES, "mass_error")


class Ring:
    """States in increasing bit-string order, 1 maps to spin +1."""

    def __init__(self, length, beta_j):
        self.length = length
        states = range(2**length)
        self.bonds = []
        self.mag = []
        for state in states:
            rotate = ((state << 1) & (2**length - 1)) | (state >> (length-1))
            walls = (state ^ rotate).bit_count()
            self.bonds.append(2*walls - length)
            self.mag.append(2*state.bit_count()/length - 1)
        self.energy = [e/length for e in self.bonds]
        weights = [math.exp(-beta_j*(e + length)) for e in self.bonds]
        total = math.fsum(weights)
        self.pi = [w/total for w in weights]
        self.eq_energy = math.fsum(p*e for p, e in zip(self.pi, self.energy))
        self.beta_j = beta_j

    def transition(self, name):
        """Each source contributes its hold mass and L possible flips."""
        if name not in KERNELS:
            raise ValueError(f"unknown kernel {name!r}")
        rows = []
        for state, energy in enumerate(self.bonds):
            moves = []
            stays = []
            for site in range(self.length):
                other = state ^ (1 << site)
                cost = self.beta_j*(self.bonds[other] - energy)
                if name == "metropolis":
                    flip = math.exp(-max(cost, 0))
                else:
                    flip = 1/(1 + math.exp(cost))
                moves.append((other, flip/self.length))
                stays.append((1-flip)/self.length)
            rows.append([(state, math.fsum(stays)), *moves])
        return rows

    def observe(self, prob):
        e = math.fsum(p*x for p, x in zip(prob, self.energy))
        m = math.fsum(p*x for p, x in zip(prob, self.mag))
        tv = 0.5*math.fsum(abs(p-q) for p, q in zip(prob, self.pi))
        return (e, m, abs(e - self.eq_energy), abs(m), tv, abs(1-math.fsum(prob)))


def advance(prob, rows):
    result = [0.0]*len(prob)
    for mass, row in zip(prob, rows):
        for dest, weight in row:
            result[dest] += mass*weight
    return result


def initial_bits(name, length):
    names = {"plus": "1"*length, "minus": "0"*length,
             "alternating": ("10"*length)[:length]}
    sample = names.get(name, name)
    if len(sample) != length or set(sample) - {"0", "1"}:
        raise ValueError(f"initial {name!r} needs {length} binary digits or plus/minus/alternating")
    return sample


def validate(settings):
    expected = {"lengths", "beta_j", "initials", "steps", "epsilon"}
    if not isinstance(settings, dict) or set(settings) != expected:
        raise ValueError(f"settings require exactly {sorted(expected)}")
    lengths, betas, initials = (settings[key] for key in ("lengths", "beta_j", "initials"))
    for vals in (lengths, betas, initials):
        if not isinstance(vals, list) or not vals:
            raise ValueError("lengths, beta_j and initials must be nonempty lists")
    if any(type(n) is not int or not 3 <= n <= 12 for n in lengths):
        raise ValueError("length must be an integer in [3,12]")
    if any(type(b) not in (int, float) or not 0 <= b <= 10 for b in betas):
        raise ValueError("beta_j must be finite and between 0 and 10")
    if any(type(s) is not str for s in initials):
        raise ValueError("initials must be strings")
    for vals in (lengths, betas, initials):
        if len(set(vals)) != len(vals):
            raise ValueError("duplicate values in experiment grid")
    for n, initial in product(lengths, initials):
        initial_bits(initial, n)
    if type(settings["steps"]) is not int or not 0 <= settings["steps"] <= 10000:
        raise ValueError("steps must be an integer in [0,10000]")
    if type(settings["epsilon"]) not in (int, float) or not 0 < settings["epsilon"] < 1:
        raise ValueError("epsilon must be between zero and one")


class InfiniteTemperatureBand:
    """Exact integer tests using hypercube shells about any fixed starting state.

    path_counts[d] counts paths to one particular vertex at Hamming distance d.
    All vertices in a shell have equal probability.
    """

    def __init__(self, ring, initial_state, kernel, epsilon):
        n = ring.length
        self.n = n
        self.holds = n if kernel == "heatbath" else 0
        self.branches = n + self.holds
        self.shell_sizes = [math.comb(n, d) for d in range(n+1)]
        self.path_counts = [1] + [0]*n
        self.den = 1
        self.e_num = ring.bonds[initial_state]
        self.m_num = 2*initial_state.bit_count()-n
        self.eps_num, self.eps_den = epsilon.as_integer_ratio()

    def labels(self):
        states = 1 << self.n
        tv_num = sum(size*abs(count*states-self.den)
                     for size, count in zip(self.shell_sizes, self.path_counts))
        unit_den = self.n*self.den
        exact = ((abs(self.e_num), unit_den), (abs(self.m_num), unit_den),
                 (tv_num, 2*states*self.den))
        return tuple("out" if num*self.eps_den > den*self.eps_num else "in"
                     for num, den in exact)

    def advance(self):
        n = self.n
        counts = [0, *self.path_counts, 0]
        self.path_counts = [d*counts[d] + self.holds*counts[d+1] + (n-d)*counts[d+2]
                            for d in range(n+1)]
        self.den *= self.branches
        self.e_num *= self.branches-4
        self.m_num *= self.branches-2


def classify_float(value, epsilon, n, step):
    # Numerical screening allowance, deliberately exposed, not an interval proof.
    guard = 64*(n+1)*(step+1)*math.ulp(1.0)
    if value > epsilon + guard:
        return "out"
    if value < epsilon - guard:
        return "in"
    return "near"


def window_label(bounds, horizon):
    lo, hi = bounds
    if lo == hi:
        return "" if lo > horizon else str(lo)
    upper = ">T" if hi > horizon else str(hi)
    return f"uncertain[{lo},{upper}]"


def window_order(energy, magnetization, horizon):
    if energy[1] < magnetization[0]:
        return "energy_first"
    if magnetization[1] < energy[0]:
        return "magnetization_first"
    if energy == magnetization and energy[0] == energy[1] <= horizon:
        return "tie"
    return "undetermined"


def compressed_writer(stack, path):
    raw = stack.enter_context(path.open("wb"))
    gz = stack.enter_context(gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0))
    return csv.writer(stack.enter_context(io.TextIOWrapper(gz, encoding="utf-8", newline="")))


def execute(settings, out, trace_states=False):
    validate(settings)
    steps = settings["steps"]
    eps = settings["epsilon"]
    # Refuse replacement so an edited input or existing results cannot be lost.
    out.mkdir(parents=True, exist_ok=False)
    (out/"settings.json").write_text(json.dumps(settings, indent=2, ensure_ascii=False)+"\n")
    print(f"Horizon {steps} proposals | epsilon {eps} | >T = right censored")
    print(" L  betaJ initial       kernel        E       M      TV")
    with ExitStack() as stack:
        raw = compressed_writer(stack, out/"curves.csv.gz")
        raw.writerow((*KEYS, "step", *READINGS, "energy_band", "magnetization_band", "tv_band"))
        snapshot = compressed_writer(stack, out/"states.csv.gz")
        snapshot.writerow((*KEYS, "step", "bits", "probability", "equilibrium"))
        summary = csv.writer(stack.enter_context((out/"summary.csv").open("w", newline="")))
        summary.writerow((*KEYS, "horizon", "epsilon", "eq_energy", "energy_t", "magnetization_t",
                          "tv_t", "order", "final_energy_bias", "final_magnetization_bias",
                          "final_tv", "max_mass_error"))
        for n, beta in product(settings["lengths"], settings["beta_j"]):
            ring = Ring(n, beta)
            for kernel in KERNELS:
                rows = ring.transition(kernel)
                for initial in settings["initials"]:
                    label = (n, beta, initial, kernel)
                    prob = [0.0]*len(rows)
                    source = int(initial_bits(initial, n), 2)
                    prob[source] = 1
                    exact = InfiniteTemperatureBand(ring, source, kernel, eps) if beta == 0 else None
                    certain_out = [-1]*3
                    possible_out = [-1]*3
                    max_drift = 0.0
                    for step in range(steps+1):
                        e, m, eb, mb, tv, drift = ring.observe(prob)
                        bands = (exact.labels() if exact else
                                 tuple(classify_float(v, eps, n, step) for v in (eb, mb, tv)))
                        raw.writerow((*label, step, e, m, eb, mb, tv, drift, *bands))
                        max_drift = max(max_drift, drift)
                        for j, band in enumerate(bands):
                            if band == "out":
                                certain_out[j] = step
                            if band != "in":
                                possible_out[j] = step
                        if step == steps or trace_states:
                            snapshot.writerows((*label, step, format(s, f"0{n}b"), p, ring.pi[s])
                                               for s, p in enumerate(prob))
                        if step < steps:
                            prob = advance(prob, rows)
                            if exact:
                                exact.advance()
                    bounds = [(a+1, b+1) for a, b in zip(certain_out, possible_out)]
                    times = [window_label(pair, steps) for pair in bounds]
                    order = window_order(bounds[0], bounds[1], steps)
                    summary.writerow((*label, steps, eps, ring.eq_energy, *times, order,
                                      eb, mb, tv, max_drift))
                    times_text = [t or ">T" for t in times]
                    print(f"{n:2}  {beta:5g} {initial:13} {kernel:11} "
                          + " ".join(f"{x:>6}" for x in times_text))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, help="JSON parameter grid, see examples/study.json")
    parser.add_argument("-L", type=int, help="size of ring, default 6")
    parser.add_argument("--beta-j", type=float, help="dimensionless coupling, default 0.7")
    parser.add_argument("--initial", help="plus, minus, alternating, or an L-digit binary string")
    parser.add_argument("--steps", type=int, help="single-site proposals, default 320")
    parser.add_argument("--epsilon", type=float, help="absolute tolerance, default 0.05")
    parser.add_argument("--all-states", action="store_true", help="save state probabilities at every step")
    parser.add_argument("--out", type=Path, required=True, help="new directory for results")
    args = parser.parse_args()
    try:
        if args.study:
            if any(x is not None for x in (args.L, args.beta_j, args.initial, args.steps, args.epsilon)):
                parser.error("--study cannot be combined with single-run parameters")
            settings = json.loads(args.study.read_text())
        else:
            settings = {"lengths": [6 if args.L is None else args.L],
                        "beta_j": [0.7 if args.beta_j is None else args.beta_j],
                        "initials": ["plus" if args.initial is None else args.initial],
                        "steps": 320 if args.steps is None else args.steps,
                        "epsilon": 0.05 if args.epsilon is None else args.epsilon}
        execute(settings, args.out, args.all_states)
    except (ValueError, OSError) as err:
        parser.exit(2, f"spin_window: {err}\n")


if __name__ == "__main__":
    main()
