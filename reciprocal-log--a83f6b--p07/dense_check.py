"""Compare exact bucket flow, independently enumerated plans and V1 row DP."""
from itertools import combinations_with_replacement
from random import Random
from time import perf_counter
from dense import bucket_options
from matching import options
from spike import brute


def measure(function, a, b, window):
    start = perf_counter()
    result = function(a, b, window)
    return result, perf_counter() - start


def run():
    words = [v for n in range(4) for v in combinations_with_replacement(range(4), n)]
    checks = 0
    for a in words:
        for b in words:
            for w in (0, 1, 2):
                answer = bucket_options(a, b, w)
                assert (answer.score, answer.partners, answer.optional_left, answer.optional_right) == brute(a, b, w)
                checks += 1
    print(f'{checks} exhaustive cases agree on objective, all partners and optional endpoints.')
    rng = Random(619311)
    for _ in range(120):
        a = sorted(rng.choices(range(18), k=rng.randrange(3, 15)))
        b = sorted(rng.choices(range(18), k=rng.randrange(3, 15)))
        w = rng.randrange(0, 7)
        assert bucket_options(a, b, w) == options(a, b, w)
    print('120 seeded medium cases agree with the original exact row DP.')
    cases = [
        ('45x45 identical', [0] * 45, [0] * 45, 3, True),
        ('30x36 mixed repeated minutes', [t for t in range(6) for _ in range(5)],
         [t for t in range(1, 7) for _ in range(6)], 3, True),
        ('55x55 distinct minute keys', list(range(55)), list(range(1, 56)), 3, True),
        ('180x180 offset and mixed counts', [0] * 120 + [4] * 60,
         [1] * 95 + [5] * 85, 3, False),
        ('300x250 tied rows', [0] * 300, [0] * 250, 0, False),
    ]
    for label, a, b, w, reference in cases:
        got, elapsed = measure(bucket_options, a, b, w)
        row_cost = len(a) * len(b) * (len(a) * len(b) + len(a) + len(b))
        print(f'{label}: {got.score[0]} pairs, {-got.score[1]} min, {len(got.partners)} candidate row pairs; '
              f'{len(got.optional_left)} left and {len(got.optional_right)} right optionally unmatched; '
              f'bucket {elapsed:.4f}s; V1 default {"manual" if row_cost > 2_000_000 else "exact"}')
        if reference:
            base, base_s = measure(options, a, b, w)
            assert got == base
            print(f'    forced V1 row solver agrees on every edge and free endpoint ({base_s:.4f}s).')
        if label.startswith('300x250'):
            assert got.score == (250, 0) and len(got.partners) == 75000
            assert len(got.optional_left) == 300 and not got.optional_right
        if label.startswith('180x180'):
            # All 180 can pair only if 25 early-left rows use later-right rows.
            # Gap 5 exceeds the window, so 25 surplus remain on each side.
            assert got.score == (155, -155)
    assert bucket_options([0] * 501, [0] * 501, 3) is None
    print('501x501 exceeds the 250,000 candidate-row output bound; manual review retained.')


if __name__ == '__main__':
    run()
