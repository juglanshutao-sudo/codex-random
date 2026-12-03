"""Build the finite ACO cancellation-score oracle used by the project test suite."""
import csv
import itertools
import sys


def all_bag_counts():
    """All multisets of four bags. A dead bag and an off-board bag both score zero."""
    counts = []
    for hole in range(5):
        for board in range(5 - hole):
            counts.append((hole, board, 4 - hole - board))
    return counts


def rows():
    for a, b, opener in itertools.product(all_bag_counts(), all_bag_counts(), ('A', 'B')):
        # Cancel a point from each side until one of the two piles is empty.
        a_credit = [1] * (3 * a[0] + a[1])
        b_credit = [1] * (3 * b[0] + b[1])
        while a_credit and b_credit:
            a_credit.pop()
            b_credit.pop()
        next_opener = 'A' if a_credit else 'B' if b_credit else opener
        yield (*a, *b, opener, len(a_credit), len(b_credit), next_opener)


if __name__ == '__main__':
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['a_hole', 'a_board', 'a_zero', 'b_hole', 'b_board', 'b_zero',
                     'opener', 'a_awarded', 'b_awarded', 'next_opener'])
    writer.writerows(rows())
