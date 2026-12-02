"""Check bit-boundary positions with known two-block answers; run from frozen project."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from lcs import bitvector, dense, sparse, match_count

trials = 0
for left_count in (0, 1, 29, 30, 31, 63, 64, 65, 130):
    for right_count in (1, 30, 31, 64, 65, 129):
        left = 'a' * left_count + 'b' * right_count
        right = 'b' * right_count + 'a' * left_count
        for candidate, answer in ((right, max(left_count, right_count)), (left, len(left))):
            assert match_count(left, candidate) == left_count**2 + right_count**2
            assert [f(left, candidate) for f in (bitvector, dense, sparse)] == [answer] * 3
            trials += 1
print(f'{trials} block pairs, 3 exact solvers each; all answers match')
print('a^65 b^64 vs itself or reversed blocks: R=8321, LCS 129 or 65')
