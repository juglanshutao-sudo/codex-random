"""Deterministic hybrid room benchmark. Time in seconds, power in kW."""
from dataclasses import dataclass, field
import math


@dataclass(frozen=True)
class Config:
    cold: float = 8.0
    hot: float = 34.0
    low: float = 19.0
    high: float = 21.0
    tau: float = 14400.0
    power: float = 2.6


@dataclass
class Event:
    time_s: float
    temperature_c: float
    new_mode: str


@dataclass
class Run:
    events: list[Event] = field(default_factory=list)
    energy_kwh: float = 0.0
    max_excursion_c: float = 0.0
    evaluations: int = 0


@dataclass
class Reference:
    events: list[float]
    energy_kwh: float
    warm_s: float
    cool_s: float


def validate(cfg, horizon):
    if not all(math.isfinite(x) for x in (*vars(cfg).values(), horizon)):
        raise ValueError("model and horizon must be finite")
    if horizon <= 0 or cfg.tau <= 0 or cfg.power < 0 or cfg.low >= cfg.high:
        raise ValueError("positive horizon and tau, ordered thresholds, and nonnegative power required")


def oracle(cfg, horizon):
    """Cycle-index formula with a truncated last cycle; no numerical stepping."""
    validate(cfg, horizon)
    width = cfg.high - cfg.low
    warm = (cfg.tau * math.log1p(width / (cfg.hot - cfg.high))
            if cfg.hot > cfg.high else math.inf)
    cool = (cfg.tau * math.log1p(width / (cfg.low - cfg.cold))
            if cfg.cold < cfg.low else math.inf)
    if not math.isfinite(warm + cool):
        events = [warm] if warm <= horizon else []
        return Reference(events, cfg.power * min(horizon, warm) / 3600, warm, cool)
    period = warm + cool
    cycles = int(horizon // period)
    remainder = horizon - cycles * period
    events = []
    for k in range(cycles + 1):
        warm_end = k * period + warm
        cool_end = (k + 1) * period
        if warm_end <= horizon:
            events.append(warm_end)
        if cool_end <= horizon:
            events.append(cool_end)
    on_time = cycles * warm + min(remainder, warm)
    return Reference(events, cfg.power * on_time / 3600, warm, cool)


def simulate(cfg, horizon, step, method):
    """Run endpoint detection or bracket each crossing and restart within step."""
    validate(cfg, horizon)
    if not math.isfinite(step) or step <= 0 or method not in ("endpoint", "split"):
        raise ValueError("positive finite step and method endpoint or split required")
    run = Run()
    temp, on, now = cfg.low, True, 0.0
    on_time = 0.0

    def flow(duration):
        run.evaluations += 1
        equilibrium = cfg.hot if on else cfg.cold
        return temp + (equilibrium - temp) * (-math.expm1(-duration / cfg.tau))

    def crossed(value):
        if on:
            return cfg.hot > cfg.high and value >= cfg.high
        return cfg.cold < cfg.low and value <= cfg.low

    for index in range(1, math.ceil(horizon / step) + 1):
        stop = min(index * step, horizon)
        while now < stop:
            duration = stop - now
            end_temp = flow(duration)
            hit = crossed(end_temp)
            next_time = stop
            if method == "split" and hit:
                lo, hi = 0.0, duration
                while hi - lo > 1e-9:
                    mid = (lo + hi) / 2
                    if mid == lo or mid == hi:
                        break
                    if crossed(flow(mid)):
                        hi = mid
                    else:
                        lo = mid
                duration = hi
                next_time = min(stop, now + hi)
                end_temp = flow(duration)
            if on:
                on_time += duration
            run.max_excursion_c = max(run.max_excursion_c, end_temp-cfg.high, cfg.low-end_temp)
            temp = end_temp
            now = next_time
            if hit:
                run.events.append(Event(now, temp, "off" if on else "on"))
                on = not on
    run.energy_kwh = cfg.power * on_time / 3600
    return run


def benchmark(cfg, horizon, steps):
    ref = oracle(cfg, horizon)
    rows = []
    detail = []
    for step in steps:
        for method in ("endpoint", "split"):
            run = simulate(cfg, horizon, step, method)
            differences = [abs(event.time_s - exact)
                           for event, exact in zip(run.events, ref.events)]
            rows.append(dict(
                step_s=step, method=method, events=len(run.events),
                reference_events=len(ref.events), unmatched_events=abs(len(run.events)-len(ref.events)),
                max_event_error_s=max(differences, default=None),
                energy_kwh=run.energy_kwh, reference_energy_kwh=ref.energy_kwh,
                energy_bias_kwh=run.energy_kwh-ref.energy_kwh, max_excursion_c=run.max_excursion_c,
                flow_evaluations=run.evaluations,
            ))
            for i in range(max(len(run.events), len(ref.events))):
                event = run.events[i] if i < len(run.events) else None
                exact = ref.events[i] if i < len(ref.events) else None
                detail.append(dict(step_s=step, method=method, ordinal=i+1, new_mode="off" if i%2 == 0 else "on",
                                   observed_s=event.time_s if event else None, reference_s=exact,
                                   delay_s=event.time_s-exact if event and exact is not None else None,
                                   observed_c=event.temperature_c if event else None))
    return rows, detail
