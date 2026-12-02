"""Four equally likely ordered resamples from [0, 1] provide a tiny oracle."""
from itertools import product

def main():
    sample = (0, 1)
    counts = sorted(sample[a] + sample[b] for a, b in product(range(2), repeat=2))
    mixed_count_probability = 0.5
    finite_coverage = mixed_count_probability * counts.count(1) / len(counts)
    print("x=1: ordered resample counts (sorted)", counts)
    print(f"n=2 p=.5: ideal coverage={mixed_count_probability} B=1 coverage={finite_coverage}")
    assert counts == [0, 1, 1, 2] and finite_coverage == 0.25

if __name__ == "__main__":
    main()
