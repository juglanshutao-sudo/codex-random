"""Compare the optimizer with all possible break subsets on small inputs."""
import itertools
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from layout import choose, measure

def oracle(widths, spaces, penalties, limit, line_limit):
    n = len(widths)
    options = []
    for lines in range(1, line_limit + 1):
        for internal in itertools.combinations(range(1, n), lines - 1):
            stops = internal + (n,)
            start, score = 0, 0
            for end in stops:
                used = sum(widths[start:end]) + sum(spaces[start+1:end])
                if used > limit:
                    break
                score += (limit-used)**2 + penalties[end]
                start = end
            else:
                options.append((lines, score, stops))
    return min(options)[2] if options else None

def run():
    cases = 0
    for n in range(1, 7):
        for widths in itertools.product([1, 2], repeat=n):
            spaces = [i % 2 for i in range(n)]
            penalties = {i: (i % 3 if i < n else 0) for i in range(n+1)}
            for limit in range(2, 9):
                for lines in (1, 2, 3):
                    assert choose(widths, spaces, penalties, limit, lines) == oracle(
                        widths, spaces, penalties, limit, lines)
                    cases += 1
    for s, expected in [('你', 2), ('e\u0301', 1), ('👩🏽‍💻', 2), ('🇨🇳', 2), ('&amp;',1)]:
        assert measure(s) == ([expected], 1)
    print(f"optimal-layout oracle: {cases} cases; Unicode/entity measurements: 5 passed")

if __name__ == "__main__":
    run()
