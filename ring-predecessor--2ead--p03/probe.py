"""V0. Deliberately test the index-overlap cases before building the CLI."""
import csv
import sys

from oracle import forward_histogram, states
from transfer import boundary_counts, word_product


def main():
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(("rule", "length", "target", "forward", "trace", "open"))
    for rule in (0, 30, 90, 170, 204, 255):
        for n in (1, 2, 3):
            oracle = forward_histogram(rule, n)
            for word in states(n):
                count, open_count = boundary_counts(word_product(rule, word))
                assert count == oracle[word], (rule, word, count, oracle[word])
                output.writerow((rule, n, word, oracle[word], count, open_count))


if __name__ == "__main__":
    main()
