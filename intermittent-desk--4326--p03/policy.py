"""Exact seven-day planning costs under the registered synthetic demand law."""
import csv
from fractions import Fraction as F
import sys


def distribution(p, days=7):
    """Zero with probability 1-p, otherwise one of the integers 1..5."""
    if not 0 <= p <= 1 or type(days) is not int or days < 0:
        raise ValueError("probability must be in [0,1] and days a nonnegative integer")
    daily = [1-p] + [p/5]*5
    weights = [F(1)]
    for _ in range(days):
        total = [F(0)] * (len(weights) + 5)
        for units, mass in enumerate(weights):
            for increment, chance in enumerate(daily):
                total[units + increment] += mass * chance
        weights = total
    return weights


def cost(weights, planned, shortage):
    return sum(prob * (planned - k if planned >= k else shortage * (k - planned))
               for k, prob in enumerate(weights))


def optimal(weights, shortage):
    threshold = F(shortage, 1 + shortage)
    accumulated = F(0)
    for units, probability in enumerate(weights):
        accumulated += probability
        if accumulated >= threshold:
            return units
    raise ValueError("distribution has insufficient mass")


def report():
    table = csv.writer(sys.stdout, lineterminator="\n")
    table.writerow(["p","shortage","mean_units","optimal_units","mean_cost","optimal_cost"])
    for p in [F(1,20), F(3,20), F(3,10)]:
        weights = distribution(p)
        mean = sum(k * prob for k, prob in enumerate(weights))
        for shortage in (1, 4, 9):
            units = optimal(weights, shortage)
            table.writerow([p, shortage, mean, units, cost(weights, mean, shortage),
                            cost(weights, units, shortage)])


if __name__ == "__main__":
    report()
