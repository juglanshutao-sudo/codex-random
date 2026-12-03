"""Exact closed-form checks at the public 18-row input limit."""
from math import comb, factorial

from rook import LIMIT, analyze


n = LIMIT
full = analyze(((1<<n)-1,)*n, include_hits=True)
if full["rook_numbers"] != [comb(n,k)**2*factorial(k) for k in range(n+1)]:
    raise AssertionError("full board coefficients")
if full["hit_counts"] != [0]*n+[factorial(n)]:
    raise AssertionError("full board hit counts")
print(f"n={n} full board, legal={full['legal']}, largest signed-term magnitude={max(map(abs,full['signed_terms']))}")
sparse = analyze((1,2)+(0,)*(n-2), include_hits=True)
two = factorial(n-2)
one = 2*(factorial(n-1)-factorial(n-2))
zero = factorial(n)-one-two
if sparse["hit_counts"] != [zero, one, two]+[0]*(n-2):
    raise AssertionError("two independent bans")
print(f"n={n} two independent bans: exact hit counts for 0, 1, 2 = {zero}, {one}, {two}")
