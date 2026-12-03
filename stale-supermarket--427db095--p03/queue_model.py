"""Paired FIFO simulations using integer microticks. Standard library only."""
import csv
from collections import deque
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from random import Random

SCALE = 1_000_000


def ticks(value):
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"invalid time {value!r}") from exc
    if not number.is_finite() or number.copy_abs() > 10**12:
        raise ValueError(f"time outside supported range: {value}")
    if number.is_zero():
        return 0
    sign, digits, exponent = number.as_tuple()
    shift = exponent + 6
    if shift < 0:
        if -shift > len(digits) or any(digits[shift:]):
            raise ValueError(f"time must be a multiple of 0.000001: {value}")
        digits = digits[:shift]
        shift = 0
    coefficient = 0
    for digit in digits:
        coefficient = 10 * coefficient + digit
    result = coefficient * 10**shift
    return -result if sign else result


def seconds(t):
    """Convert integer microticks exactly without decimal-context arithmetic."""
    if t is None:
        return None
    whole, fraction = divmod(abs(t), SCALE)
    decimal_part = f"{fraction:06d}".rstrip("0") or "0"
    return Decimal(f"{'-' if t < 0 else ''}{whole}.{decimal_part}")


@dataclass(frozen=True)
class Job:
    arrival: int
    service: int
    a: int
    b: int
    tie: int


def load_jobs(path, n):
    jobs = []
    with open(path, newline='', encoding='utf-8') as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ['arrival', 'service', 'a', 'b', 'tie']:
            raise ValueError('expected CSV header arrival,service,a,b,tie')
        for row in rows:
            try:
                if None in row or None in row.values():
                    raise ValueError('wrong number of fields')
                job = Job(ticks(row['arrival']), ticks(row['service']),
                          int(row['a']), int(row['b']), int(row['tie']))
                if job.arrival < (jobs[-1].arrival if jobs else 0):
                    raise ValueError('arrivals must be nonnegative and sorted')
                if job.service <= 0:
                    raise ValueError('service must be positive')
                if not (0 <= job.a < n and 0 <= job.b < n and job.a != job.b):
                    raise ValueError('candidates must be distinct server indices')
                if job.tie not in (0, 1):
                    raise ValueError('tie must be 0 or 1')
                jobs.append(job)
            except ValueError as exc:
                raise ValueError(f'{path}:{rows.line_num}: {exc}') from exc
    return jobs


def generate(n, rho, batch, horizon, seed):
    rng = Random(seed)
    jobs = []
    arrival = 0
    while True:
        arrival += max(1, round(rng.expovariate(n * rho / batch) * SCALE))
        if arrival >= horizon:
            return jobs
        for _ in range(batch):
            a = rng.randrange(n)
            b = rng.randrange(n - 1)
            if b >= a:
                b += 1
            service = max(1, round(rng.expovariate(1) * SCALE))
            jobs.append(Job(arrival, service, a, b, rng.randrange(2)))


@dataclass(frozen=True)
class Routing:
    id: int
    server: int
    snapshot: int | None
    seen_a: int | None
    seen_b: int | None
    true_a: int
    true_b: int
    start: int
    finish: int
    wait: int
    other_wait: int
    wrong: bool


def simulate(jobs, n, policy, period=0):
    """Queues store sorted departure times, including the job in service."""
    if n < 2 or policy not in ('random', 'fresh', 'stale') or period < 0:
        raise ValueError('invalid server count, policy or period')
    queues = [deque() for _ in range(n)]
    completed = [0] * n
    busy = [0] * n
    routes = []

    def release(i, t):
        queue = queues[i]
        while queue and queue[0] <= t:
            queue.popleft()
            completed[i] += 1
        return len(queue)

    published = -1
    board = [0] * n
    for index, job in enumerate(jobs):
        t, a, b = job.arrival, job.a, job.b
        if policy == 'stale' and period:
            stamp = (t // period) * period
            if stamp != published:
                # No arrival between the previous job and this crossed boundary.
                # All earlier unused publications can be skipped.
                board = [release(i, stamp) for i in range(n)]
                published = stamp
        x, y = release(a, t), release(b, t)
        if policy == 'random':
            u = v = stamp = None
            server = a
        else:
            if policy == 'fresh' or not period:
                u, v, stamp = x, y, t
            else:
                u, v, stamp = board[a], board[b], published
            if u == v:
                server = (a, b)[job.tie]
            else:
                server = a if u < v else b
        alternate = queues[b if server == a else a]
        other_wait = max(0, alternate[-1] - t) if alternate else 0
        queue = queues[server]
        start = max(t, queue[-1]) if queue else t
        finish = start + job.service
        queue.append(finish)
        busy[server] += finish - start
        wrong = (x if server == a else y) > min(x, y)
        routes.append(Routing(index, server, stamp, u, v, x, y,
                              start, finish, start - t, other_wait, wrong))
    drain = max((q[-1] for q in queues if q), default=0)
    for i in range(n):
        release(i, drain)
    return routes, completed, busy
