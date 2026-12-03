"""Compare every short word to a recursive interval oracle and the inverse."""
import csv
import sys
from functools import cache
from itertools import product
from dyadic import make_word, simplest, stalk_value


@cache
def recursive(word):
    left = [recursive(word[:i]) for i, ch in enumerate(word) if ch == 'B']
    right = [recursive(word[:i]) for i, ch in enumerate(word) if ch == 'R']
    return simplest(max(left, default=None), min(right, default=None))


def main():
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('ground_up', 'edge_weights', 'option_recursion', 'inverse'))
    for size in range(8):
        for letters in product('BR', repeat=size):
            word = ''.join(letters)
            value = stalk_value(word)
            other = recursive(word)
            restored = make_word(value)
            writer.writerow((word, value, other, restored))
            assert value == other and restored == word, word


if __name__ == '__main__':
    main()
