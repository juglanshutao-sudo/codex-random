"""Bounded exhaustive spike. All best monotone matches, including null possibilities."""
from functools import cache

source = [('A', '1', 'present'), ('A','2','present'), ('A','3','source_missing'),
          ('A','4','blank_optional'), ('S','1','present'), ('S','1','present')]
delivery = [('A','1'), ('S','1')]

@cache
def solve(i, j):
    if i == len(source) and j == len(delivery):
        return 0, {()}
    moves = []
    if i < len(source):
        score, paths = solve(i + 1, j)
        moves.append((score, paths))
    if j < len(delivery):
        moves.append(solve(i, j + 1))
    if i < len(source) and j < len(delivery) and source[i][:2] == delivery[j]:
        score, paths = solve(i + 1, j + 1)
        moves.append((score + 1, {((i+1,j+1),) + path for path in paths}))
    best = max(s for s, _ in moves)
    return best, set().union(*(p for s, p in moves if s == best))

score, paths = solve(0, 0)
print('Optimal matched pairs:', score)
for path in sorted(paths):
    print('Source/delivery row pairs:', path)
assert paths == {((1,1),(5,2)), ((1,1),(6,2))}
print('The optional blank and source-missing records stay unmatched; neither repeated S.1 is certain.')
