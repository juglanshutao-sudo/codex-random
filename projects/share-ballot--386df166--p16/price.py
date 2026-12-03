"""Least common cap that collects an exact positive project cost."""
from fractions import Fraction


def cap(balances, cost):
    wallets = sorted(balances)
    unpaid = Fraction(cost)
    for index, balance in enumerate(wallets):
        share = unpaid / (len(wallets) - index)
        if share <= balance:
            return share
        unpaid -= balance
    return None
