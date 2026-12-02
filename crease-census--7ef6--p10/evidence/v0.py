"""Small independent truth-table feasibility experiment."""
from itertools import product

cross = [''.join(s) for s in product('MV', repeat=4) if abs(s.count('M')-s.count('V')) == 2]
print('equal cross', len(cross), cross)
print('60° minimum with MM', [s for s in cross if s.startswith('MM') and s[0] != s[1]])
left = [s[0] for s in cross if s[1:] == 'MMM']
right = [s[0] for s in cross if s[1:] == 'VVV']
print('shared edge domains', left, right, 'intersection', sorted(set(left)&set(right)))
assert len(cross) == 8 and left == ['V'] and right == ['M']
