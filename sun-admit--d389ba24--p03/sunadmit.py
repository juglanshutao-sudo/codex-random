"""Minute-resolution solar admission experiment. Energies in integer mJ."""
import argparse
import csv
from collections import deque
from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

DAY = 1440
IDLE = 4
TASK = 100
BOOT = 40
WAKE = 90
ROOT = Path(__file__).resolve().parent
WEATHERS = ('clear', 'flicker', 'overcast', 'boulder')


@dataclass(frozen=True)
class Slot:
    clock: int
    harvest: int
    request: bool


def measured():
    values = []
    last = 0.0
    with (ROOT / 'data/boulder.csv').open() as source:
        for row in csv.DictReader(source):
            utc = int(row['minute_utc'])
            if utc != len(values):
                raise ValueError('non-contiguous UTC minutes')
            if int(row['qc']) == 0:
                last = max(0.0, float(row['ghi_w_m2']))
            values.append(((utc - 420) % DAY, last))
    if len(values) != DAY:
        raise ValueError('incomplete day')
    return values


def make_trace(weather, seed):
    # Separate streams prevent weather-dependent workload changes.
    sky = random.Random(seed)
    jobs = random.Random(10_000 + seed)
    if weather == 'boulder':
        samples = measured()
    else:
        samples = []
        cloud = False
        for step in range(4 * DAY):
            clock = (step + 360) % DAY
            sun = max(0., math.sin(math.pi * (clock - 360) / 720))
            if weather == 'flicker':
                if sky.random() < (0.085 if cloud else 0.045):
                    cloud = not cloud
                factor = 0.08 if cloud else 1.
            elif weather == 'overcast':
                factor = 0.025 if (step // 480) % 5 in (1, 2, 3) else 0.40
            elif weather == 'clear':
                factor = 1.
            else:
                raise ValueError('unknown weather')
            samples.append((clock, 1000 * sun * factor))
    return [Slot(t, round(0.24 * ghi), jobs.random() < 0.56) for t, ghi in samples]


def reserve_target(clock, history, capacity, use_weather=True):
    # Idealized known civil day/night (06–18) independent of actual weather.
    if clock < 360:
        night_minutes = 360 - clock
    elif clock >= 1080:
        night_minutes = DAY + 360 - clock
    else:
        night_minutes = max(0, 720 - (1080 - clock) * 3)
    clock_target = night_minutes * IDLE
    if not use_weather:
        return min(capacity, clock_target)
    recent = sorted(history)
    low = recent[(len(recent) - 1) // 4]
    cloudy_margin = max(0, IDLE - low) * 30
    return min(capacity, clock_target + cloudy_margin)


def simulate(trace, policy, capacity=3600, fixed=0.30, log=None, initial_mj=None):
    if capacity < WAKE or not 0 <= fixed <= 1:
        raise ValueError('capacity must cover wake threshold, reserve fraction in [0, 1]')
    if policy not in ('greedy', 'fixed', 'clock', 'budget'):
        raise ValueError('unknown policy')
    charge = capacity // 2 if initial_mj is None else initial_mj
    if not isinstance(charge, int) or not 0 <= charge <= capacity:
        raise ValueError('initial charge must be an integer mJ between 0 and capacity')
    online = True
    history = deque(maxlen=30)
    stats = dict(requests=0, served=0, off_minutes=0, trips=0, boots=0,
                 spill_mj=0, harvest_mj=0, base_mj=0)
    for step, slot in enumerate(trace):
        before = charge
        history.append(slot.harvest)
        charge += slot.harvest
        spill = max(0, charge - capacity)
        charge -= spill
        boot = 0
        if not online and charge >= WAKE:
            boot = BOOT
            charge -= boot
            online = True
        base = min(charge, IDLE) if online else 0
        if online and base < IDLE:
            stats['trips'] += 1
            online = False
        charge -= base
        target = 0
        if policy == 'fixed':
            target = round(capacity * fixed)
        elif policy in ('clock', 'budget'):
            target = reserve_target(slot.clock, history, capacity, use_weather=(policy == 'budget'))
        served = online and slot.request and charge >= target + TASK
        charge -= int(served) * TASK
        if before + slot.harvest != charge + spill + boot + base + served * TASK:
            raise ArithmeticError('energy accounting failure')
        stats['requests'] += slot.request
        stats['served'] += served
        stats['off_minutes'] += not online
        stats['boots'] += bool(boot)
        stats['spill_mj'] += spill
        stats['harvest_mj'] += slot.harvest
        stats['base_mj'] += base
        if log:
            log.writerow([step, slot.clock, slot.harvest, int(slot.request), target,
                          before, spill, base, boot, int(served), int(online), charge])
    stats['slots'] = len(trace)
    stats['end_mj'] = charge
    return stats


def write_trace_header(writer):
    writer.writerow('step local_min harvest_mj request reserve_mj start_mj spill_mj base_mj boot_mj served online end_mj'.split())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weather', choices=WEATHERS, default='flicker')
    parser.add_argument('--seed', type=int, default=100)
    parser.add_argument('--capacity', type=int, default=3600, help='storage capacity in mJ')
    parser.add_argument('--initial-mj', type=int, help='initial stored mJ (default: half full, online)')
    parser.add_argument('--fixed', type=float, default=0.30)
    parser.add_argument('--policy', choices=['budget','clock','greedy','fixed'], default='budget')
    parser.add_argument('--ledger', type=Path, help='write a minute-by-minute CSV ledger')
    args = parser.parse_args()
    if args.capacity < WAKE or not 0 <= args.fixed <= 1:
        parser.error('capacity must be >= 90 mJ and --fixed in [0,1]')
    if args.initial_mj is not None and not 0 <= args.initial_mj <= args.capacity:
        parser.error('--initial-mj must be between 0 and capacity')
    trace = make_trace(args.weather, args.seed)
    if args.ledger:
        with args.ledger.open('w', newline='') as stream:
            writer = csv.writer(stream)
            write_trace_header(writer)
            result = simulate(trace, args.policy, args.capacity, args.fixed, writer, initial_mj=args.initial_mj)
    else:
        result = simulate(trace, args.policy, args.capacity, args.fixed, initial_mj=args.initial_mj)
    w = csv.DictWriter(sys.stdout, result)
    w.writeheader()
    w.writerow(result)


if __name__ == '__main__':
    main()
