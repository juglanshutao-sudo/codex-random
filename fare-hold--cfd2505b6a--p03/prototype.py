"""两座原型，按等可能的单次航班逐笔结算。"""
import csv
import sys


def rows():
    for case, arrivals in [('always_one', [1, 1]), ('zero_or_two', [0, 2])]:
        for hold in range(3):
            low_receipt = 4 * (2 - hold)
            receipts = [low_receipt + 10 * min(d, hold) for d in arrivals]
            yield case, hold, *receipts, sum(receipts) / len(receipts)


if __name__ == '__main__':
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['scenario', 'hold', 'flight_A', 'flight_B', 'expected'])
    out.writerows(rows())
