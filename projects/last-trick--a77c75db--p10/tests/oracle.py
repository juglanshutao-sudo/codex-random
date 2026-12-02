"""Cross-check the JS engine with whole-trick tables and backward induction."""
import itertools
import json
from pathlib import Path
import random
import subprocess

RANKS = "23456789TJQKA"
SUITS = "SHDC"
HERE = Path(__file__).resolve().parent


def eligible(hand, lead):
    follow = [card for card in hand if card.startswith(lead)]
    return follow or list(hand)


def outcomes(hands, leader, trump, prefix=()):
    """Enumerate compatible full tricks with each card still in its original hand."""
    ordered = [hands[(leader + i) % 4] for i in range(4)]
    for opening in (prefix[:1] or ordered[0]):
        candidates = [[opening]] + [eligible(hand, opening[0]) for hand in ordered[1:]]
        for trick in itertools.product(*candidates):
            if trick[:len(prefix)] == prefix:
                yield trick


def next_trick(hands, leader, trump, trick):
    winning_suit = trump if any(card[0] == trump for card in trick) else trick[0][0]
    best = max((RANKS.index(card[1]), i) for i, card in enumerate(trick)
               if card[0] == winning_suit)[1]
    winner = (leader + best) % 4
    rest = [tuple(c for c in hand if c != trick[(i-leader) % 4])
            for i, hand in enumerate(hands)]
    return rest, winner


def scores(hands, leader, trump, prefix=()):
    """Price complete trick tuples, then reduce groups with identical prefixes."""
    if not hands[0]:
        return {}
    table = {}
    for trick in outcomes(hands, leader, trump, prefix):
        rest, winner = next_trick(hands, leader, trump, trick)
        continuations = scores(rest, winner, trump)
        back_up = max if winner % 2 == 0 else min
        table[trick] = int(winner % 2 == 0) + (
            back_up(continuations.values()) if continuations else 0
        )
    for index in range(3, len(prefix), -1):
        grouped = {}
        for segment, payoff in table.items():
            grouped.setdefault(segment[:-1], []).append(payoff)
        back_up = max if (leader + index) % 2 == 0 else min
        table = {k: back_up(v) for k, v in grouped.items()}
    return {segment[-1]: payoff for segment, payoff in table.items()}


def samples():
    rng = random.Random(92384)
    deck = [s + r for s in SUITS for r in RANKS]
    for size, trump, lead in itertools.product((1, 2, 3), "NSHDC", range(4)):
        cards = rng.sample(deck, 4 * size)
        hands = [cards[i:i+size] for i in range(0, len(cards), size)]
        board = dict(hands=hands, leader=lead, trump=trump, target=size)
        prefix, history, won, tricks = (), [], 0, 0
        while True:
            remaining = scores(hands, lead, trump, prefix)
            priced = {c: won + v for c, v in remaining.items()}
            turn = (lead + len(prefix)) % 4
            yield dict(board=board, history=history.copy(), won=won,
                       prices=priced, tricks=tricks, turn=turn if priced else None)
            if not remaining:
                break
            card = rng.choice(list(remaining))
            history.append(dict(seat=turn, card=card))
            prefix += (card,)
            if len(prefix) == 4:
                hands, lead = next_trick(hands, lead, trump, prefix)
                won += int(lead % 2 == 0)
                tricks += 1
                prefix = ()


def catalogue():
    script = "import {deals} from './deals.mjs'; console.log(JSON.stringify(deals))"
    raw = subprocess.check_output(["node", "--input-type=module", "-e", script],
                                  cwd=HERE.parent, text=True)
    for deal in json.loads(raw):
        board = deal["board"]
        values = scores(board["hands"], board["leader"], board["trump"])
        select = min if board["leader"] % 2 else max
        assert select(values.values()) == board["target"], deal
        print(f"Board {deal['number']} {deal['name']}: target {board['target']}, "
              + ", ".join(f"{k}={v}" for k, v in values.items()))


def main():
    cases = list(samples())
    subprocess.run(["node", str(HERE / "compare.mjs")], check=True, text=True,
                   input=json.dumps(cases))
    for size in (1, 2, 3):
        subset = [c for c in cases if len(c["board"]["hands"][0]) == size]
        print(f"{size} trick(s): {len(subset)} prefix states, "
              f"{sum(len(c['prices']) for c in subset)} legal action values")
    print("60 seeded deals, 5 strains × 4 opening seats × 3 sizes, seed 92384")
    catalogue()


if __name__ == "__main__":
    main()
