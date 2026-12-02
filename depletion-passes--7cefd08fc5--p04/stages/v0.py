"""Direct small-population oracle: binomial probabilities, standard library."""
import argparse
import math


def probability(counts, abundance):
    available = abundance
    sizes = []
    for catch in counts:
        sizes.append(available)
        available -= catch
    total = sum(counts)
    exposure = sum(sizes)
    detection = total / exposure if exposure else 0.0
    return math.prod(math.comb(n, c) * detection**c * (1-detection)**(n-c)
                     for n, c in zip(sizes, counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("counts", nargs="+", type=int)
    parser.add_argument("--cap", type=int, default=30)
    args = parser.parse_args()
    if len(args.counts) < 2 or min(args.counts) < 0 or not sum(args.counts) <= args.cap <= 80:
        parser.error("use two or more nonnegative catches; total <= cap <= 80")
    print("N,likelihood")
    for n in range(sum(args.counts), args.cap + 1):
        print(f"{n},{probability(args.counts,n):.16g}")
