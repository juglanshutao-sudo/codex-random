"""Finite, integer-millisecond one-car simulator. No third-party dependencies."""
from collections import defaultdict, deque
from dataclasses import dataclass, field
from math import ceil
from statistics import mean


@dataclass(frozen=True)
class Rider:
    id: int
    arrival_ms: int
    origin: int
    destination: int

    @property
    def direction(self):
        return 1 if self.destination > self.origin else -1


@dataclass
class Run:
    rides: dict = field(default_factory=dict)  # id -> (board_ms, exit_ms)
    distance: int = 0
    seat_floors: int = 0
    peak_load: int = 0
    stops: int = 0
    last_exit_ms: int = 0


def sign(value):
    return (value > 0) - (value < 0)


def dispatch(policy, floor, heading, car_calls, hall_calls):
    """Input halls expose only (origin, direction) and oldest (arrival, id)."""
    if car_calls:
        # All boarded passengers travel in one direction until they alight.
        return sign(car_calls[0] - floor)
    if not hall_calls:
        return heading
    if policy == "nearest" or not heading:
        origin, direction = min(
            hall_calls, key=lambda h: (abs(h[0] - floor), hall_calls[h])
        )
        return sign(origin - floor) or direction
    if (floor, heading) in hall_calls or any(
        sign(origin - floor) == heading for origin, _ in hall_calls
    ):
        return heading
    return -heading


def replay(riders, policy, *, capacity=6, floors=12, travel_ms=3000, dwell_ms=4000,
           admit_at_close=False):
    if policy not in ("sweep", "nearest"):
        raise ValueError("policy must be sweep or nearest")
    if min(capacity, travel_ms, dwell_ms) < 1 or floors < 2:
        raise ValueError("positive capacity/travel/dwell and at least two floors required")
    trace = sorted(riders, key=lambda r: (r.arrival_ms, r.id))
    if len({r.id for r in trace}) != len(trace):
        raise ValueError("each passenger ID must be unique")
    for r in trace:
        if (r.arrival_ms < 0 or r.origin == r.destination
                or not (0 <= r.origin < floors and 0 <= r.destination < floors)):
            raise ValueError(f"invalid passenger {r.id}: check arrival and floors")

    pending = deque(trace)
    queues = defaultdict(deque)
    onboard = []
    boards = {}
    run = Run()
    t = floor = heading = 0

    def board(rider, pickup):
        onboard.append(rider)
        boards[rider.id] = pickup
        run.peak_load = max(run.peak_load, len(onboard))

    while pending or queues or onboard:
        if not onboard and not queues and pending and t < pending[0].arrival_ms:
            t = pending[0].arrival_ms
            heading = 0
        while pending and pending[0].arrival_ms <= t:
            r = pending.popleft()
            queues[r.origin, r.direction].append(r)
        exiting = [r for r in onboard if r.destination == floor]
        for r in exiting:
            run.rides[r.id] = (boards[r.id], t)
            run.last_exit_ms = t
        onboard = [r for r in onboard if r.destination != floor]
        # The dispatcher has no reference to the future queue or hidden destinations.
        calls = {h: (q[0].arrival_ms, q[0].id) for h, q in queues.items()}
        heading = dispatch(policy, floor, heading, [r.destination for r in onboard], calls)
        if not calls and not onboard and (floor == 0 or floor == floors - 1):
            heading = 1 if floor == 0 else -1
        here = (floor, heading)
        if exiting or (here in queues and len(onboard) < capacity):
            run.stops += 1
            while here in queues and len(onboard) < capacity:
                board(queues[here].popleft(), t)
                if not queues[here]:
                    del queues[here]
            close = t + dwell_ms
            last_admission = close if admit_at_close else close - 1
            while pending and pending[0].arrival_ms <= last_admission:
                r = pending.popleft()
                if (r.origin, r.direction) == here and len(onboard) < capacity:
                    board(r, r.arrival_ms)
                else:
                    queues[r.origin, r.direction].append(r)
            t = close
        elif onboard or queues:
            floor += heading
            if not 0 <= floor < floors:
                raise RuntimeError("dispatch crossed building boundary")
            t += travel_ms
            run.distance += 1
            run.seat_floors += len(onboard)
    return run


def rank(values, probability):
    return sorted(values)[ceil(probability * len(values)) - 1]


def metrics(trace, run, capacity, window_ms):
    if not trace:
        return {"passengers": 0, "p95_wait_s": None, "mean_wait_s": None,
                "max_wait_s": None, "p95_journey_s": None, "mean_journey_s": None,
                "long_fraction": None, "waiting_at_cutoff": 0, "in_car_at_cutoff": 0,
                "distance_floors": 0, "seat_load_fraction": None, "peak_load": 0,
                "stops": 0, "last_exit_s": None}
    waits = [(run.rides[r.id][0] - r.arrival_ms) / 1000 for r in trace]
    journeys = [(run.rides[r.id][1] - r.arrival_ms) / 1000 for r in trace]
    return {
        "passengers": len(trace), "p95_wait_s": rank(waits, .95), "mean_wait_s": mean(waits),
        "max_wait_s": max(waits), "p95_journey_s": rank(journeys, .95),
        "mean_journey_s": mean(journeys), "long_fraction": sum(w > 120 for w in waits) / len(waits),
        "waiting_at_cutoff": sum(r.arrival_ms <= window_ms < run.rides[r.id][0] for r in trace),
        "in_car_at_cutoff": sum(b <= window_ms < e for b, e in run.rides.values()),
        "distance_floors": run.distance,
        "seat_load_fraction": run.seat_floors / (capacity * run.distance),
        "peak_load": run.peak_load, "stops": run.stops, "last_exit_s": run.last_exit_ms / 1000,
    }
