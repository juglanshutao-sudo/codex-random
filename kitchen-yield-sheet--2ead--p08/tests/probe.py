"""Independent V0 arithmetic oracle; runs with Python's standard library."""
from fractions import Fraction as F
from math import ceil


def buy(amount, step):
    return ceil(amount / step) * step


if __name__ == "__main__":
    factor, step = F("0.61"), F("0.5")
    lines = [F(2) / factor, F(20, 16) / factor]
    eggplant = F(10) / F("0.81")
    assert lines[0] == F(200, 61) and buy(lines[0], step) == F(7, 2)
    assert eggplant == F(1000, 81)
    assert buy(sum(lines), step) == F(11, 2)
    assert sum(buy(q, step) for q in lines) == 6
    print(f"watermelon: 2 lb EP -> {lines[0]} lb AP -> {buy(lines[0],step)} lb")
    print(f"eggplant: 10 lb EP -> {eggplant} lb AP")
    print(f"watermelon: 2 lb + 20 oz EP -> {sum(lines)} lb AP")
    print(f"combined order: {buy(sum(lines),step)} lb; separate orders: 6 lb")
    print(f"AP left: {buy(sum(lines),step)-sum(lines)} lb")
