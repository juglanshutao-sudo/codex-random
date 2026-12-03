"""Tilt correction, axial concentration and whole-site resampling."""
from dataclasses import dataclass
import csv

import numpy as np


GRID = np.arange(-20, 121)
LOSS = 0.00025


def vector(dec, inc):
    d, i = np.deg2rad(np.broadcast_arrays(dec, inc))
    return np.stack((np.cos(i)*np.cos(d), np.cos(i)*np.sin(d), np.sin(i)), axis=-1)


def angles(v):
    n, e, down = np.moveaxis(v, -1, 0)
    return np.rad2deg(np.arctan2(e, n)) % 360, np.rad2deg(np.arctan2(down, np.hypot(n, e)))


def rotate(v, axis, degrees):
    """Active right-handed rotation. axis and v have trailing N,E,D dimension."""
    t = np.deg2rad(np.asarray(degrees))[..., None]
    c, s = np.cos(t), np.sin(t)
    return v*c + np.cross(axis, v)*s + axis*np.sum(axis*v, axis=-1, keepdims=True)*(1-c)


@dataclass
class Sites:
    ids: list
    obs: np.ndarray
    strike: np.ndarray
    dip: np.ndarray

    def adjusted(self, fraction):
        return rotate(self.obs, vector(self.strike, 0), -np.asarray(fraction)[..., None]*self.dip)


def read_sites(path):
    columns = ['site', 'dec_deg', 'inc_deg', 'strike_deg', 'dip_deg']
    ids, values = [], []
    with open(path, newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        if len(set(header)) != len(header):
            raise ValueError('line 1: duplicate CSV column name')
        if not set(columns).issubset(header):
            raise ValueError('expected columns ' + ','.join(columns))
        for row in reader:
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f'line {line}: field count differs from header')
            try:
                name = (row['site'] or '').strip()
                numbers = np.array([float(row[key]) for key in columns[1:]])
            except (ValueError, TypeError) as exc:
                raise ValueError(f'line {line}: invalid number') from exc
            d, i, s, b = numbers
            if (not np.isfinite(numbers).all() or not 0 <= d < 360 or not -90 <= i <= 90
                    or not 0 <= s < 360 or not 0 <= b <= 90):
                raise ValueError(f'line {line}: angle outside range')
            if not name or name in ids:
                raise ValueError(f'line {line}: missing or duplicate site ID')
            ids.append(name)
            values.append(numbers)
    if len(ids) < 2:
        raise ValueError('at least two distinct site rows required')
    d, i, s, b = np.array(values).T
    return Sites(ids, vector(d, i), s, b)


CASES = {'post': 0, 'partial': 65, 'pre': 100, 'mixed': 65, 'uniform': 65, 'near_axis': 65}


def simulate(case, seed, count=24, rms=3):
    truth = CASES[case]
    rng = np.random.default_rng(seed)
    strikes = np.where(np.arange(count) % 2, 180., 0.)
    dips = rng.uniform(30, 60, count)
    if case == 'uniform':
        strikes.fill(0)
        dips.fill(45)
    dec, inc = (2, 0) if case == 'near_axis' else (60, 40)
    mean = vector(dec, inc)
    east = vector(dec+90, 0)
    steep = np.cross(mean, east)
    u, v = rng.normal(0, np.deg2rad(rms)/np.sqrt(2), size=(2, count))
    radii = np.hypot(u, v)
    magnetization = np.cos(radii)[:, None]*mean + np.sinc(radii/np.pi)[:, None]*(
        u[:, None]*east + v[:, None]*steep)
    # Polarity independent of limb. Preserve exactly the same noise across cases.
    if case == 'mixed':
        magnetization[::4] *= -1
        magnetization[1::4] *= -1
    obs = rotate(magnetization, vector(strikes, 0), dips*truth/100)
    return Sites([f'S{j+1:02}' for j in range(count)], obs, strikes, dips)


def profile(sites):
    directions = sites.adjusted(GRID/100.)
    tensors = np.einsum('gni,gnj->gnij', directions, directions)
    tau = np.linalg.eigvalsh(tensors.mean(axis=1))[:, -1]
    resultant = np.linalg.norm(directions.mean(axis=1), axis=1)
    return tau, resultant, tensors


def diagnose(tau):
    mask = tau >= np.max(tau)-LOSS
    ends = np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
    bands = [(int(GRID[a]), int(GRID[b-1])) for a, b in ends]
    span = float(np.ptp(tau))
    peak = int(GRID[np.argmax(tau)])
    if span <= 1e-12:
        status = 'flat'
    elif len(bands) != 1 or bands[-1][1]-bands[0][0] > 20:
        status = 'weak'
    elif peak in (GRID[0], GRID[-1]):
        status = 'edge'
    else:
        status = 'resolved'
    return dict(status=status, peak=peak if status == 'resolved' else None,
                bands=bands, tau_max=float(np.max(tau)), amplitude=span)


def endpoint_comparison(tau):
    """Signed endpoint effect; suppress numerical ties within the flat-curve tolerance."""
    difference = float(tau[GRID == 100][0] - tau[GRID == 0][0])
    if abs(difference) <= 1e-12:
        return None, difference
    return (100 if difference > 0 else 0), difference


def bootstrap(tensors, n_draws, seed):
    """Multinomial counts are equivalent to drawing distinct site rows with replacement."""
    rng = np.random.default_rng(seed)
    count = tensors.shape[1]
    for _ in range(n_draws):
        indices = rng.integers(0, count, count)
        weights = np.bincount(indices, minlength=count)/count
        combined = np.einsum('n,gnij->gij', weights, tensors)
        result = diagnose(np.linalg.eigvalsh(combined)[:, -1])
        yield indices, result
