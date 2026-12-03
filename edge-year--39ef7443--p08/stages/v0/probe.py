"""Hand-read rows from Kodak TI-2660 p2, restricted to commercial 16mm."""
rows = {"circle triangle": [1923, 1943, 1963], "circle circle circle": [1928, 1948],
        "plus plus": [1968], "circle": [1936, 1956, 1976]}
for mark, years in rows.items():
    print(mark, years)
naive = list(range(1928, 1982, 20))
assert naive != rows["circle circle circle"]
print("counterexample: period arithmetic for three circles", naive)
acquired_by = 1950
assert [year for year in rows["circle triangle"] if year <= acquired_by] == [1923, 1943]
print("acquisition 1948..1950, circle triangle", [1923, 1943])
