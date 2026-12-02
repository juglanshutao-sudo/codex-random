"""Seam Archive rules. Cores are strings in oldest-to-youngest order."""
import random
from dataclasses import dataclass, replace

NAMES = ("Amber", "Blue")
WELLS = "ABCDE"
ROCK = "RSC"

@dataclass(frozen=True)
class Survey:
    seed: int
    bases: str
    cards: tuple
    cycle: str

    @classmethod
    def deal(cls, seed):
        rng = random.Random(seed)
        bases = list("RRSSC")
        rng.shuffle(bases)
        cards = ["RS", "SC", "CR"] * 2 + rng.sample(["RS", "SC", "CR"], 2)
        rng.shuffle(cards)
        cycle = "".join(rng.sample(list(ROCK), 3))
        return cls(seed, "".join(bases), tuple(cards), cycle)

    def tariffs(self, player):
        pairs = [self.cycle[i] + self.cycle[(i+1)%3] for i in range(3)]
        if player:
            pairs = [p[::-1] for p in pairs]
        return dict(zip(pairs, (3, 2, 2)))

@dataclass(frozen=True)
class State:
    wells: tuple
    archive: tuple = ((), ())
    permits: tuple = (2, 2)
    player: int = 0
    used: int = 0
    closing: int = 0

    @classmethod
    def start(cls, survey):
        return cls(tuple(survey.bases))

def price(core, tariff):
    return 1 + sum(tariff.get(x + y, 0) for x, y in zip(core, core[1:]))

def scores(survey, state):
    return tuple(sum(price(core, survey.tariffs(p)) for _, core in entries)
                 for p, entries in enumerate(state.archive))

def legal(state):
    if state.closing == 2:
        return []
    digs = ["core " + w for w, s in zip(WELLS, state.wells) if s]
    if state.used == 8:
        return digs or ["pass"]
    moves = [action + " " + well for action in ("lay", "flip") for well in WELLS[:-1]]
    if state.permits[state.player]:
        moves.extend(digs)
    return moves

def play(survey, state, move):
    if move not in legal(state):
        raise ValueError(f"unavailable move {move!r}; available: {', '.join(legal(state)) or 'game over'}")
    player = state.player
    data = {"player": 1-player}
    if state.used == 8:
        data["closing"] = state.closing + 1
    if move == "pass":
        return replace(state, **data)
    action, well = move.split()
    idx = WELLS.index(well)
    wells = list(state.wells)
    if action == "core":
        entries = list(state.archive)
        entries[player] += ((well, wells[idx]),)
        data["archive"] = tuple(entries)
        wells[idx] = ""
        if state.used < 8:
            permits = list(state.permits)
            permits[player] -= 1
            data["permits"] = tuple(permits)
    else:
        card = survey.cards[state.used]
        if action == "flip":
            card = card[::-1]
        wells[idx] += card[0]
        wells[idx+1] += card[1]
        data["used"] = state.used + 1
    return replace(state, wells=tuple(wells), **data)

def estimate(survey, state):
    points = scores(survey, state)
    margin = 10 * (points[0] - points[1])
    if state.closing == 2:
        return margin
    prospects = []
    for p in range(2):
        prospects.append(max((price(core, survey.tariffs(p)) for core in state.wells if core), default=0))
    return margin + 4*(prospects[0]-prospects[1]) + 7*(state.permits[0]-state.permits[1])

def recommend(survey, state, depth=2):
    """Adversarial lookahead. Ties follow printed action/well order."""
    def value(s, remaining):
        if remaining == 0 or s.closing == 2:
            return estimate(survey, s)
        choose = min if s.player else max
        return choose(value(play(survey, s, m), remaining-1) for m in legal(s))
    choose = min if state.player else max
    return choose(legal(state), key=lambda m: value(play(survey, state, m), depth-1))
