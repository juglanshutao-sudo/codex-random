"""Compare row ownership and conservative eighths with a model using fractions."""
from fractions import Fraction
from math import ceil

checks = 0
for start in range(56):
    for rows in range(1, 169):
        by_page = {}
        for position in range(start, start + rows):
            page = position // 56 + 1
            by_page[page] = by_page.get(page, 0) + 1
        eighths = (rows + 6) // 7
        expected = ceil(sum(Fraction(value, 56) for value in by_page.values()) * 8)
        assert expected == eighths and sum(by_page.values()) == rows
        checks += 1
print(f"{checks} page-position and row-count combinations agree")
print("boundary: 7+1 rows -> 2 eighths; 1+6 rows across pages -> 1 eighth")
