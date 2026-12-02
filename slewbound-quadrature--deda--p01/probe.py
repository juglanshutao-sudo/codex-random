"""Independent V0 envelope quadrature on a fine mesh. No imports from solver."""
import csv
import sys


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["a", "b", "duration", "floor", "ceiling", "slew", "lower", "upper", "locf", "linear"])
    for a, b, ceiling in [(2, 2, 4), (0, 0, 1), (0, 4, 4)]:
        h, n = 4, 4000
        t = [h*i/n for i in range(n+1)]
        lower = [max(0, a-x, b-h+x) for x in t]
        upper = [min(ceiling, a+x, b+h-x) for x in t]
        def integral(y):
            return h/n * (sum(y) - (y[0]+y[-1])/2)
        out.writerow([a, b, h, 0, ceiling, 1, integral(lower), integral(upper), a*h, (a+b)*h/2])


if __name__ == "__main__":
    main()
