"""Two nonpreemptive, identical servers. Time is measured in integer minutes."""
from collections import deque
from dataclasses import dataclass
from heapq import heapify, heappop, heappush
from random import Random

POLICIES = ("static", "pool", "eager", "guarded")
SCENARIOS = ("fixed", "mixed")
PRIOR = 4


@dataclass(frozen=True)
class Ticket:
    arrival: int
    service: int


@dataclass
class Visit:
    start: int = -1
    finish: int = -1
    server: int = -1
    moves: int = 0


def generate(scenario, seed, n):
    if scenario not in SCENARIOS or n < 1:
        raise ValueError("unknown scenario or nonpositive number of tickets")
    arrivals, services = Random(2 * seed), Random(2 * seed + 1)
    tickets, now = [], 0
    for i in range(n):
        if i:
            now += arrivals.randrange(6)
        service = 4 if scenario == "fixed" else (19 if services.randrange(6) == 0 else 1)
        tickets.append(Ticket(now, service))
    return tickets


def choose_move(lines, busy, moved, policy, walk):
    """Router sees queue membership, service occupancy and move history only."""
    best = None
    for source in (0, 1):
        target = 1 - source
        target_len = len(lines[target]) + busy[target]
        for pos, ticket_id in enumerate(lines[source]):
            difference = pos + busy[source] - target_len
            if difference <= 0:
                continue
            if policy == "guarded" and (moved[ticket_id] or PRIOR * difference <= walk):
                continue
            # Eager chooses the largest apparent saving. Guarded helps the oldest eligible ticket.
            key = (-difference, ticket_id) if policy == "eager" else (ticket_id, -difference)
            if best is None or key < best[0]:
                best = (key, source, target, ticket_id)
    return best[1:] if best else None


def simulate(tickets, policy, walk, log=False):
    if policy not in POLICIES or type(walk) is not int or walk < 0:
        raise ValueError("invalid policy or walk")
    if not tickets:
        raise ValueError("empty ticket list")
    previous = 0
    for ticket in tickets:
        if (type(ticket.arrival) is not int or type(ticket.service) is not int
                or ticket.arrival < previous or ticket.service <= 0):
            raise ValueError("arrival must be a sorted nonnegative integer; service a positive integer")
        previous = ticket.arrival
    lines = [deque(), deque()]
    busy = [False, False]
    visits = [Visit() for _ in tickets]
    moved = [0] * len(tickets)
    trace = []
    # Kind priority at equal times: completion (0), return (1), new arrival (2).
    events = [(ticket.arrival, 2, i, -1) for i, ticket in enumerate(tickets)]
    heapify(events)

    def record(action, number, server):
        if log:
            trace.append((now, action, number, server))

    def dispatch():
        for server in (0, 1):
            line = lines[0 if policy == "pool" else server]
            if busy[server] or not line:
                continue
            number = line.popleft()
            visit = visits[number]
            visit.start, visit.server = now, server
            visit.finish = now + tickets[number].service
            busy[server] = True
            heappush(events, (visit.finish, 0, number, server))
            record("start", number, server)

    while events:
        now = events[0][0]
        while events and events[0][0] == now:
            _, kind, number, server = heappop(events)
            if kind == 0:
                busy[server] = False
                record("finish", number, server)
            elif kind == 1:
                lines[server].append(number)
                record("return", number, server)
            else:
                server = 0 if policy == "pool" else min(
                    (0, 1), key=lambda s: len(lines[s]) + busy[s])
                lines[server].append(number)
                record("join", number, server)
        dispatch()
        if policy in ("eager", "guarded"):
            decision = choose_move(lines, busy, moved, policy, walk)
            if decision:
                source, target, number = decision
                lines[source].remove(number)
                moved[number] += 1
                visits[number].moves += 1
                record("walk", number, target)
                if walk:
                    heappush(events, (now + walk, 1, number, target))
                else:
                    lines[target].append(number)
                    record("return", number, target)
                    dispatch()
    if any(v.start < 0 for v in visits):
        raise RuntimeError("unfinished tickets after drain")
    return visits, trace
