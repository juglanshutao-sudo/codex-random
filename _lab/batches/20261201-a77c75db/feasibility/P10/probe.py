"""Bounded preflight. Explore twelve small deals by whole-trick recursion."""
import random
from collections import Counter

RANKS = '23456789TJQKA'

def moves(hand, table):
    follows = [c for c in hand if table and c[0] == table[0][0]]
    return follows or hand

def solve(hands, leader, trump):
    if not hands[0]:
        return {}
    def explore(table):
        seat = (leader + len(table)) % 4
        if len(table) < 4:
            scores = {c: explore(table + (c,)) for c in moves(hands[seat], table)}
            if not table:
                return scores
            return (min if seat % 2 else max)(scores.values())
        # Rank only the cards eligible to win this trick.
        suit = trump if any(c[0] == trump for c in table) else table[0][0]
        candidates = [i for i,c in enumerate(table) if c[0] == suit]
        winner = (leader + max(candidates, key=lambda i: RANKS.index(table[i][1]))) % 4
        remaining = [list(hand) for hand in hands]
        for i,c in enumerate(table):
            remaining[(leader+i)%4].remove(c)
        next_moves = solve(remaining, winner, trump)
        return int(winner%2 == 0) + ((min if winner%2 else max)(next_moves.values()) if next_moves else 0)
    return explore(())

if __name__ == '__main__':
    rng = random.Random(417)
    deck = [s+r for s in 'SHDC' for r in RANKS]
    for i in range(12):
        cards = rng.sample(deck, 12)
        hands = [cards[j:j+3] for j in range(0,12,3)]
        leader, trump = (i % 2)*2, ('-','H','S')[i%3]
        scores = solve(hands,leader,trump)
        print(f"{i:2} leader={'NESW'[leader]} trump={trump} hands(N,E,S,W)={hands} choice_NS={scores}")
