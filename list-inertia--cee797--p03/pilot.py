"""V0. Enumerate request words independently of any transition-state compression."""
from fractions import Fraction as F
from itertools import product


def enumerate_cost(weights, rho, initial, steps):
    mean = [F(), F()]
    mass = F()
    for word in product(range(len(weights)), repeat=steps):
        probability = F(weights[word[0]], sum(weights))
        for a, b in zip(word, word[1:]):
            probability *= rho * (a == b) + (1-rho) * F(weights[b], sum(weights))
        front, trans = list(initial), list(initial)
        costs = [0, 0]
        for symbol in word:
            i, j = front.index(symbol), trans.index(symbol)
            costs[0] += i + 1
            costs[1] += j + 1
            front.insert(0, front.pop(i))
            if j:
                trans[j], trans[j-1] = trans[j-1], trans[j]
        for k, total in enumerate(costs):
            mean[k] += probability * total / steps
        mass += probability
    return mass, *mean


if __name__ == "__main__":
    print("rho,steps,words,mass,mtf,transpose,gap")
    for rho in (F(0), F(1, 2), F(9, 10), F(1)):
        for t in range(1, 7):
            mass, m, s = enumerate_cost([6, 3, 1], rho, (0, 1, 2), t)
            print(f"{rho},{t},{3**t},{mass},{m},{s},{m-s}")
