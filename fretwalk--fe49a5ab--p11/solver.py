"""Exact ranked string/fret routes, retaining the least expensive hand positions."""
from dataclasses import dataclass
from heapq import nsmallest
from typing import NamedTuple


class State(NamedTuple):
    string: int
    fret: int
    position: int


class Weights(NamedTuple):
    shift: int = 3
    cross: int = 2
    reach: int = 1


class Measures(NamedTuple):
    shift: int
    cross: int
    reach: int


@dataclass(slots=True)
class Node:
    cost: int
    tab_id: int
    state: State
    previous: "Node | None"


def candidates(pitch, tuning, frets, span):
    """Tuning is given from the physically last string down to string one."""
    for string, opened in enumerate(reversed(tuning), 1):
        fret = pitch - opened
        if 0 <= fret <= frets:
            if fret:
                low, high = max(1, fret - span + 1), fret
            else:
                low, high = 1, max(frets, 1)
            for position in range(low, high + 1):
                yield State(string, fret, position)


def measures(previous, current):
    return Measures(
        abs(current.position - previous.position) if previous else 0,
        abs(current.string - previous.string) if previous else 0,
        max(0, current.fret - current.position - 1),
    )


def ranked(pitches, tuning, frets, span, weights, k, pins=None):
    """Return (score, states) in score order, with unique tablature per route."""
    previous = {}
    for index, pitch in enumerate(pitches):
        pin = pins[index] if pins else None
        layer = [s for s in candidates(pitch, tuning, frets, span) if pin is None or s.string == pin]
        if not layer:
            raise ValueError(f"pitched note {index + 1} (MIDI {pitch}) is unreachable on this neck")
        current = {}
        tab_ids = {}
        for state in layer:
            reach_cost = weights.reach * max(0, state.fret - state.position - 1)
            if index == 0:
                tab_id = tab_ids.setdefault(state.string, len(tab_ids))
                current[state] = [Node(reach_cost, tab_id, state, None)]
                continue
            # All competing prefixes ending here have identical possible suffixes.
            # Keep the cheapest posture witness per tab before pruning to K tabs.
            winners = {}
            for old_state, old_nodes in previous.items():
                increment = (weights.shift * abs(state.position - old_state.position)
                             + weights.cross * abs(state.string - old_state.string)
                             + reach_cost)
                for prior in old_nodes:
                    cost = prior.cost + increment
                    known = winners.get(prior.tab_id)
                    if known is None or cost < known[0]:
                        winners[prior.tab_id] = (cost, prior)
            selected = nsmallest(k, winners.items(), key=lambda item: (item[1][0], item[0]))
            nodes = []
            for old_id, (cost, prior) in selected:
                tab_id = tab_ids.setdefault((old_id, state.string), len(tab_ids))
                nodes.append(Node(cost, tab_id, state, prior))
            current[state] = nodes
        previous = current

    best = {}
    for nodes in previous.values():
        for node in nodes:
            if node.tab_id not in best or node.cost < best[node.tab_id].cost:
                best[node.tab_id] = node
    routes = []
    for end in nsmallest(k, best.values(), key=lambda node: (node.cost, node.tab_id)):
        states = []
        node = end
        while node is not None:
            states.append(node.state)
            node = node.previous
        routes.append((end.cost, list(reversed(states))))
    return routes
