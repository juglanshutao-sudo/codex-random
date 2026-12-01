"""Fixed-step rain on an 800 by 360 pane. Mass is expressed in model units."""
from dataclasses import dataclass
import math
import random

import numpy as np

W, H, FPS, COUNT = 800, 360, 24, 252
CUTS = (72, 174)
SEED = 6819


@dataclass
class Drop:
    x: float
    y: float
    mass: float
    speed: float = 0.0
    mobile: bool = False

    @property
    def radius(self):
        return 2.65 * self.mass ** (1 / 3)


def merge(a, b):
    mass = a.mass + b.mass
    return Drop((a.x*a.mass + b.x*b.mass)/mass, (a.y*a.mass + b.y*b.mass)/mass,
                mass, (a.speed*a.mass + b.speed*b.mass)/mass, a.mobile or b.mobile)


class Pane:
    def __init__(self, seed=SEED):
        self.rng = random.Random(seed)
        self.drops = []
        self.film = np.zeros((H//2, W//2), dtype=np.float64)
        self.inflow = self.runoff = self.vapor = 0.0
        self.frame = -1
        self.joins = self.releases = 0
        self.hits = []
        self.phase = self.rng.uniform(0, math.tau)
        # A few existing beads establish the pane before the first shower.
        for _ in range(29):
            self.add(self.rng.uniform(4, W-4), self.rng.uniform(5, H-8),
                     self.rng.uniform(.15, 3.6))

    def add(self, x, y, mass):
        self.drops.append(Drop(x, y, mass))
        self.inflow += mass

    def deposit(self):
        rate = .70 if self.frame < CUTS[0] else 3.10 if self.frame < CUTS[1] else 0
        for _ in range(int(rate) + (self.rng.random() < rate % 1)):
            # Repeated impacts near a few wind lanes let neighbouring beads join.
            if self.rng.random() < .6:
                x = self.rng.choice([104, 242, 377, 495, 632, 732]) + self.rng.gauss(0, 11)
            else:
                x = self.rng.uniform(4, W-4)
            x = max(3, min(W-3, x))
            y = self.rng.uniform(3, H-12)
            mass = self.rng.uniform(.3, 2.0) ** 3
            self.add(x, y, mass)
            self.hits.append((self.frame, x, mass))

    def move(self, d):
        ix, iy = min(W//2-1, max(0, int(d.x/2))), min(H//2-1, max(0, int(d.y/2)))
        wet = min(1.0, self.film[iy, ix]*8)
        threshold = (4.5 + 1.4 * math.sin(d.x*.033 + d.y*.016 + self.phase))*(1-.36*wet)
        if not d.mobile and d.mass > threshold:
            d.mobile = True
            self.releases += 1
        if d.mobile and d.mass < .43*threshold:
            d.mobile = False
            d.speed = 0
        if not d.mobile:
            return
        d.speed = min(7.8, d.speed*.92 + .12 + .13*math.sqrt(d.mass))
        old_x, old_y = d.x, d.y
        d.x = max(1, min(W-2, d.x + d.speed*.23*math.sin(d.y*.049+d.x*.012+self.phase)))
        d.y += d.speed
        # Divide stripped liquid across all crossed cells, even at high velocity.
        transfer = min(d.mass*.12, .016*d.speed)
        d.mass -= transfer
        samples = max(1, math.ceil(d.speed/2))
        for i in range(samples):
            fraction = (i+.5)/samples
            sx = int((old_x + (d.x-old_x)*fraction)/2)
            sy = int((old_y + (d.y-old_y)*fraction)/2)
            if 0 <= sy < self.film.shape[0]:
                self.film[sy, sx] += transfer/samples
            else:
                self.runoff += transfer/samples

    def coalesce(self):
        # Sequential in stable deposition order. Rebuild local buckets every tick.
        bins = {}
        merged = []
        for d in self.drops:
            bx, by = int(d.x//32), int(d.y//32)
            found = False
            for u in range(bx-1, bx+2):
                for v in range(by-1, by+2):
                    for index in tuple(bins.get((u,v), ())):
                        a = merged[index]
                        if (a.x-d.x)**2+(a.y-d.y)**2 <= (.82*(a.radius+d.radius))**2:
                            m = merge(a, d)
                            merged[index] = m
                            dest = int(m.x//32), int(m.y//32)
                            if dest != (u,v):
                                bins[u,v].remove(index)
                                bins.setdefault(dest, []).append(index)
                            self.joins += 1
                            found = True
                            break
                    if found:
                        break
                if found:
                    break
            if not found:
                bins.setdefault((bx,by), []).append(len(merged))
                merged.append(d)
        self.drops = merged

    def step(self):
        self.frame += 1
        self.deposit()
        self.coalesce()
        self.vapor += float(self.film.sum())*.004
        self.film *= .996
        survivors = []
        for d in self.drops:
            self.move(d)
            if d.y >= H:
                self.runoff += d.mass
            else:
                survivors.append(d)
        self.drops = survivors

    def ledger(self):
        live = sum(d.mass for d in self.drops)
        film = float(self.film.sum())
        return dict(frame=self.frame, beads=len(self.drops), active=sum(d.mobile for d in self.drops),
                    impacts=len(self.hits), merged=self.joins, released=self.releases,
                    deposited=self.inflow, live=live, film=film, runoff=self.runoff,
                    evaporated=self.vapor, error=self.inflow-live-film-self.runoff-self.vapor)
