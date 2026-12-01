"""Exact dynamic program for a monophonic bisonoric accordion exercise."""
from collections import Counter, defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Button:
    row: int
    number: int
    push: int
    pull: int


@dataclass(frozen=True)
class Event:
    pitch: int | None
    ticks: int
    phrase: int
    direction: str | None = None


@dataclass(frozen=True)
class Limits:
    capacity: int
    start: int
    reach: int
    turns: int


@dataclass(frozen=True)
class Step:
    button: Button | None
    direction: str | None
    air: int


@dataclass
class Plan:
    turns: int
    travel: int
    steps: list[Step]


class NoRoute(Exception):
    def __init__(self, index, air_range, rejections, witness):
        self.index = index
        self.air_range = air_range
        self.rejections = rejections
        self.witness = witness
        super().__init__(f"no route at event {index}")


def closest_move(costs, moves, event, limits):
    best, winner = None, None
    for previous, (turns, _) in costs.items():
        for button, direction in moves:
            air = previous.air + (event.ticks if direction == "pull" else -event.ticks)
            leap = 0 if previous.button is None else (
                abs(previous.button.number-button.number) + abs(previous.button.row-button.row)
            )
            needed = turns + (previous.direction is not None and previous.direction != direction)
            excess = {
                "direction": int(event.direction is not None and direction != event.direction),
                "air": max(0, -air, air-limits.capacity),
                "reach": max(0, leap-limits.reach),
                "reversals": max(0, needed-limits.turns),
            }
            key = (sum(v>0 for v in excess.values()),sum(excess.values()))
            if best is None or key < best:
                best = key
                winner = {
                    "row_index":button.row, "button":button.number, "direction":direction,
                    "air_before":previous.air, "air_after":air, "capacity":limits.capacity,
                    "reach_needed":leap, "reach_allowed":limits.reach,
                    "turns_needed":needed, "turns_allowed":limits.turns,
                    "locked_direction":event.direction,
                    "violations":[k for k,v in excess.items() if v],
                }
    return winner


def solve(buttons, events, limits):
    """Minimize (direction changes, hand travel); return a witness or first empty layer."""
    choices = defaultdict(list)
    for button in buttons:
        for direction in ("push", "pull"):
            choices[getattr(button, direction)].append((button, direction))
    initial = Step(None, None, limits.start)
    costs = {initial: (0, 0)}
    parents = []
    for index, event in enumerate(events, 1):
        if event.pitch is None:
            parents.append(None)  # silent time preserves air, button position and direction
            continue
        moves = choices[event.pitch]
        next_costs, previous = {}, {}
        rejected = Counter()
        for old, (turns, distance) in costs.items():
            for button, direction in moves:
                if event.direction and direction != event.direction:
                    rejected["direction"] += 1
                    continue
                leap = 0 if old.button is None else (
                    abs(button.number-old.button.number) + abs(button.row-old.button.row)
                )
                air = old.air + (event.ticks if direction == "pull" else -event.ticks)
                changed = old.direction is not None and old.direction != direction
                new_turns = turns + changed
                if leap > limits.reach:
                    rejected["reach"] += 1
                if air < 0 or air > limits.capacity:
                    rejected["air"] += 1
                if new_turns > limits.turns:
                    rejected["reversals"] += 1
                if leap > limits.reach or not 0 <= air <= limits.capacity or new_turns > limits.turns:
                    continue
                step = Step(button, direction, air)
                cost = (new_turns, distance + leap)
                if step not in next_costs or cost < next_costs[step]:
                    next_costs[step] = cost
                    previous[step] = old
        if not next_costs:
            airs = [s.air for s in costs]
            if not moves:
                rejected["pitch"] = 1
            raise NoRoute(index, (min(airs),max(airs)), dict(rejected),
                          closest_move(costs,moves,event,limits))
        costs = next_costs
        parents.append(previous)
    end = min(costs, key=costs.get)
    turns, distance = costs[end]
    steps = []
    for previous in reversed(parents):
        if previous is None:
            steps.append(Step(None, None, end.air))
        else:
            steps.append(end)
            end = previous[end]
    return Plan(turns, distance, list(reversed(steps)))
