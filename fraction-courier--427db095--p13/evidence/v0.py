"""An isolated test of control-prime cancellation on a conditional self-loop."""
from fractions import Fraction

def run(table, n, limit=10):
    path = [n]
    for _ in range(limit):
        for f in table:
            result = n * f
            if result.denominator == 1:
                n = int(result)
                path.append(n)
                break
        else:
            break
    return path

# current=5, stop=7, temporarily returning=11, A base=2
guarded = list(map(Fraction, ['11/10', '7/5', '5/11']))
naive = list(map(Fraction, ['5/10', '7/5']))
for start, expected in [(5,[5,7]), (10,[10,11,5,7]), (20,[20,22,10,11,5,7]), (14,[14])]:
    obs = run(guarded, start)
    print('input', start, 'guarded', obs, 'direct', run(naive, start))
    assert obs == expected
bad = run([guarded[1], guarded[0], guarded[2]], 10)
print('swapped', bad)
assert bad == [10,14]
assert run(naive, 14) == [14,7]
