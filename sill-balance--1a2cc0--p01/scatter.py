"""Wet-step weak-wave study. Exact cell integrals and a second interface model."""
import argparse
from pathlib import Path

import numpy as np

from run import save_rows, solution
from water import DEFAULT, G, LENGTH, coordinates, initial

SILL = 5.
PULSE = 3.5
WIDTH = .85
OBS = 64


def primitive(x):
    """Integral of unit cos² bump from minus infinity to x."""
    d = np.clip(x - PULSE, -WIDTH, WIDTH)
    return (d + WIDTH) / 2 + WIDTH * np.sin(np.pi * d / WIDTH) / (2 * np.pi)


def mean_pulse(edges, slope, offset):
    return np.diff(primitive(slope * edges + offset)) / (slope * np.diff(edges))


def wave_parameters(height):
    if not np.isfinite(height) or not 0 <= height < 1:
        raise ValueError("weak-wave comparison requires a wet downstream bed, 0 <= height < 1 m")
    left, right = np.sqrt(G), np.sqrt(G * (1.-height))
    reflection = (left - right) / (left + right)
    transmission = 2 * left / (left + right)
    return left, right, reflection, transmission


def exact_discharge(height, amp, t, cells):
    """Linear eta and q are continuous at the step; no returning wall signals."""
    left, right, reflection, transmission = wave_parameters(height)
    if not np.isfinite(t) or t < 0 or t >= (PULSE-WIDTH)/left:
        raise ValueError("analytic comparison requires time before the first wall impact")
    if not np.isfinite(amp) or amp <= 0 or amp > .01*(1.-height):
        raise ValueError("positive amplitude must be at most 1% of the downstream depth")
    if cells < 2 or cells % 2:
        raise ValueError("observation cells must place the physical step on a face")
    edges = np.linspace(0, LENGTH, cells + 1)
    # An initially stationary pulse splits into equal left- and right-going waves.
    incident = mean_pulse(edges, 1., -left*t)
    outgoing_left = mean_pulse(edges, 1., left*t)
    reflected = mean_pulse(edges, -1., 2*SILL-left*t)
    ratio = left / right
    transmitted = mean_pulse(edges, ratio, SILL*(1-ratio)-left*t)
    return np.where(coordinates(cells) < SILL,
                    .5*amp*left*(incident-outgoing_left-reflection*reflected),
                    .5*amp*right*transmission*transmitted)


def characteristic(case):
    """Independent linear FV model using the two incoming characteristics."""
    bed, h, q = initial(case)
    rest = case["level"] - bed
    speed = np.sqrt(G * rest)
    eta = h - rest
    c = np.pad(speed, 1, mode="edge")
    cl, cr = c[:-1], c[1:]
    dx = LENGTH / len(h)
    steps = max(1, int(np.ceil(case["time"]*max(speed)/(.4*dx))))
    scale = case["time"] / (steps*dx)
    for _ in range(steps):
        surface = np.pad(eta, 1, mode="edge")
        flow = np.r_[-q[0], q, -q[-1]]
        # q + c_L*eta travels right; q - c_R*eta travels left.
        from_left = flow[:-1] + cl*surface[:-1]
        from_right = flow[1:] - cr*surface[1:]
        face_eta = (from_left - from_right) / (cl + cr)
        face_q = from_left - cl*face_eta
        eta = eta - scale*np.diff(face_q)
        q = q - scale*speed**2*np.diff(face_eta)
    return q


def compare_waves(height, amplitude, t, cells, observation=OBS):
    truth = exact_discharge(height, amplitude, t, observation)
    if not observation <= cells <= 4096 or cells % observation:
        raise ValueError("solver cells must be a multiple of observations and at most 4096")
    case = dict(DEFAULT, cells=cells, height=height, amplitude=amplitude, time=t)
    hll = solution(case, "reference").q - solution(dict(case, amplitude=0.), "reference").q
    linear = characteristic(case)
    records, profiles = [], []
    x = coordinates(observation)
    for method, fine in (("HLL-HR", hll), ("linear-characteristic", linear)):
        q = fine.reshape(observation, -1).mean(axis=1)
        for zone, mask in (("whole", np.ones(len(x), dtype=bool)), ("downstream", x >= SILL)):
            exact_peak = np.max(np.abs(truth[mask]))
            model_peak = np.max(np.abs(q[mask]))
            err = np.max(abs(q[mask] - truth[mask]))
            records.append(dict(height=height, amplitude=amplitude, t=t, cells=cells,
                                observation=observation, method=method, region=zone,
                                exact_peak=exact_peak, model_peak=model_peak,
                                peak_bias=(model_peak/exact_peak-1) if exact_peak > 1e-14 else "",
                                absolute_profile_error=err,
                                relative_profile_error=err/exact_peak if exact_peak > 1e-14 else ""))
        profiles.extend(dict(x_m=xx, method=method, cells=cells, q_model=qq, q_analytic=aa)
                        for xx, qq, aa in zip(x, q, truth))
    return records, profiles


def campaign(out):
    rows, chosen_profiles = [], []
    for height in (0., .45, .8):
        for t in (.35, .55, .75):
            for n in (128, 256, 512, 1024, 2048):
                results, profiles = compare_waves(height, 1e-5, t, n)
                rows.extend(results)
                if height == .8 and t == .55 and n in (256, 2048):
                    chosen_profiles.extend(profiles)
    save_rows(out/"wet-step.csv", rows)
    save_rows(out/"weak-profiles.csv", chosen_profiles)
    amplitude_rows = []
    for amp in (1e-6, 1e-5, 1e-4, 1e-3):
        results, _ = compare_waves(.8, amp, .55, 1024)
        amplitude_rows.extend(results)
    save_rows(out/"amplitude-check.csv", amplitude_rows)
    print(f"{len(rows)} scheme/region rows, {len(amplitude_rows)} amplitude checks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    choices = parser.add_subparsers(dest="action", required=True)
    grid = choices.add_parser("matrix")
    case = choices.add_parser("case")
    for p in (grid,case):
        p.add_argument("--out", type=Path, required=True)
    case.add_argument("--height",type=float,default=.8)
    case.add_argument("--amplitude",type=float,default=1e-5)
    case.add_argument("--time",type=float,default=.55)
    case.add_argument("--cells",type=int,default=256)
    case.add_argument("--observation",type=int,default=OBS)
    args = parser.parse_args()
    try:
        args.out.mkdir(parents=True,exist_ok=True)
        if args.action == "matrix":
            campaign(args.out)
        else:
            rows, profiles = compare_waves(args.height, args.amplitude, args.time, args.cells, args.observation)
            save_rows(args.out/"wet-step.csv",rows)
            save_rows(args.out/"weak-profiles.csv",profiles)
    except (ValueError, OSError, FloatingPointError) as error:
        parser.exit(2, f"scatter: {error}\n")


if __name__ == "__main__":
    main()
