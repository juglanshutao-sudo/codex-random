"""Independent exact rational budget check for a toy depth-three postal tree."""
from fractions import Fraction
from functools import cache

@cache
def probe(open_codes, sent):
    codes = open_codes + sent
    assert not any(a.startswith(b) for a in codes for b in codes if a != b)
    assert len(set(codes)) == len(codes)
    assert sum(Fraction(1, 2 ** len(c)) for c in codes) == 1
    for code in open_codes:
        rest = tuple(c for c in open_codes if c != code)
        probe(rest, tuple(sorted(sent + (code,))))
        if len(code) < 3:
            probe(tuple(sorted(rest + (code + '1',))), tuple(sorted(sent + (code + '0',))))
probe(('0','1'), ())
print('Verified dyadic frontier positions:', probe.cache_info().currsize)
# Only our last available matching district. Rival has independent district.
# With one turn remaining a split loses f bits. With a returning order the
# sibling is exclusively ours across the opponent's move.
for future_fee in [0, 15]:
    regular = 14 - 3
    split = 14 - 6 + max(0, future_fee - 2 * 2)
    print('future fee', future_fee, 'direct', regular, 'branch', split)
assert 14-3 > 14-6 and 14-3 < 14-6+15-4
