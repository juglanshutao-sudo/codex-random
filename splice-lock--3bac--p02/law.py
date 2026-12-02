"""Exact finite-horizon first-hit law for an iid, typical-bit deletion."""
from collections import defaultdict
from fractions import Fraction


def exact_survival(words, weights, horizon):
    """P(T>t) at 0..H. A state is (true word remainder, decoder prefix)."""
    if type(horizon) is not int or horizon < 0:
        raise ValueError("horizon must be a nonnegative integer")
    terminals = set(words.values())
    weight_sum = sum(weights.values())
    bit_mass = sum(weights[s] * len(word) for s, word in words.items())
    choices = [(word, Fraction(weights[s], weight_sum)) for s, word in words.items()]

    active = defaultdict(Fraction)
    for symbol, word in words.items():
        for d in range(len(word)):
            state = (word[d + 1:], word[:d])
            if state != ("", ""):
                active[state] += Fraction(weights[symbol], bit_mass)
    survival = [sum(active.values(), Fraction())]
    for _ in range(horizon):
        following = defaultdict(Fraction)
        for (remaining, prefix), mass in active.items():
            # A true boundary draws a fresh codeword before consuming one bit.
            options = choices if not remaining else [(remaining, 1)]
            for suffix, probability in options:
                next_prefix = prefix + suffix[0]
                if next_prefix in terminals:
                    next_prefix = ""
                state = (suffix[1:], next_prefix)
                if state != ("", ""):
                    following[state] += mass * probability
        active = following
        survival.append(sum(active.values(), Fraction()))
    return survival


def law_report(weights, books, horizon):
    result = {}
    for name, book in books.items():
        survival = exact_survival(book.words, weights, horizon)
        # For nonnegative integer T, E[min(T,H)] = sum_{t=0}^{H-1} P(T>t).
        result[name] = {"tail_probabilities": [str(x) for x in survival],
                        "capped_mean": str(sum(survival[:-1], Fraction()))}
    return {"horizon": horizon, "books": result}
