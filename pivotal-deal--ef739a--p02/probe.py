"""V0: enumerate three equally weighted voters; the middle vote wins."""
from itertools import permutations

for order in permutations("ABC"):
    pivot = order[1]
    reverse_pivot = order[::-1][1]
    print("".join(order), pivot, reverse_pivot, pivot == reverse_pivot)
