"""An intentionally independent route enumerator for short scores."""
from itertools import product
from random import Random
from unittest import TestCase, main

from engine import Button, Event, Limits, NoRoute, solve


def brute(buttons, events, limits):
    paths = [(None, None, limits.start, 0, 0)]
    for i, event in enumerate(events, 1):
        nxt = []
        for prev, old_direction, air, turns, travel in paths:
            for b, direction in product(buttons, ("push", "pull")):
                if event.pitch != getattr(b, direction) or event.direction not in (None, direction):
                    continue
                movement = 0 if prev is None else abs(b.row-prev.row) + abs(b.number-prev.number)
                end = air + (event.ticks if direction == "pull" else -event.ticks)
                reversals = turns + (prev is not None and direction != old_direction)
                if 0 <= end <= limits.capacity and movement <= limits.reach and reversals <= limits.turns:
                    nxt.append((b, direction, end, reversals, travel+movement))
        if not nxt:
            return ("failed", i)
        paths = nxt
    return min((x[3], x[4]) for x in paths)


def check_dp(buttons, events, limits):
    try:
        plan = solve(buttons, events, limits)
    except NoRoute as exc:
        return ("failed", exc.index)
    return (plan.turns, plan.travel)


class Core(TestCase):
    def test_oracle(self):
        rng = Random(3811)
        for _ in range(500):
            buttons = [Button(0,i+1,rng.randint(60,62),rng.randint(60,62)) for i in range(3)]
            events = [Event(rng.randint(60,62),rng.choice([1,1,2]),0,rng.choice([None,None,"pull","push"])) for _ in range(rng.randint(1,5))]
            cap = rng.randint(1,6)
            limits = Limits(cap,rng.randint(0,cap),rng.randint(0,2),rng.randint(0,4))
            self.assertEqual(brute(buttons, events, limits), check_dp(buttons, events, limits))

    def test_local_tie_requires_lookahead(self):
        buttons = [Button(0,1,60,61),Button(0,2,61,60)]
        events = [Event(60,1,0),Event(61,2,0,"push")]
        plan = solve(buttons, events, Limits(3,1,1,2))
        self.assertEqual([s.direction for s in plan.steps], ["pull","push"])
        self.assertEqual([s.air for s in plan.steps], [2,0])


if __name__ == "__main__":
    main()
