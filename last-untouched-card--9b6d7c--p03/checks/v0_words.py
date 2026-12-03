"""Independent three-card experiment. A word stores chosen card identities."""
import csv
import sys
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from math import factorial


def enumerate_words(deck, steps):
    order_counts = Counter()
    touch_counts = Counter()
    for word in product(deck, repeat=steps):
        last = {card: i for i, card in enumerate(word)}
        # Stable sorting preserves the initial order of all untouched cards.
        order = tuple(sorted(deck, key=lambda card: -last.get(card, -1)))
        order_counts[order] += 1
        touch_counts[len(last)] += 1
    return order_counts, touch_counts


def main():
    deck = ('A', 'B', 'C')
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['step', 'order', 'word_count', 'total_words', 'tv', 'separation',
                     'tail_two', 'tail_three'])
    for t in range(5):
        counts, touches = enumerate_words(deck, t)
        total = len(deck) ** t
        orders = list(permutations(deck))
        probs = [Fraction(counts[p], total) for p in orders]
        uniform = Fraction(1, factorial(len(deck)))
        tv = sum(abs(p - uniform) for p in probs) / 2
        sep = 1 - min(probs) / uniform
        tail_two = Fraction(touches[0] + touches[1], total)
        tail_three = 1 - Fraction(touches[3], total)
        if sum(probs) != 1 or sep != tail_two:
            raise ValueError(f"逐词计数核对失败 (t={t})")
        if t == 2 and (tv, sep, tail_three) != (Fraction(1, 6), Fraction(1, 3), 1):
            raise ValueError("两步手算基准核对失败")
        for order in orders:
            writer.writerow([t, ''.join(order), counts[order], total, tv, sep, tail_two, tail_three])


if __name__ == '__main__':
    main()
