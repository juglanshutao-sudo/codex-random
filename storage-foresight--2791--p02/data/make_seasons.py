"""Write the fixed 24-day, 8-seed benchmark CSV to stdout."""
import csv
import random
import sys

PRIOR = (1, 1, 1, 2, 5, 11, 8, 4, 1, 1, 0, 1)
DEMAND = (2, 1, 2, 2, 2, 2, 3, 2, 2, 2, 1, 2)


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(("scenario", "day", "inflow_units", "demand_units", "prior_units"))
    for seed in range(8):
        rng = random.Random(279100 + seed)
        noise = rng.choices((-1, 0, 1), weights=(1, 2, 1), k=24)
        for regime in ("announced", "false-alarm", "late-pulse"):
            for t, jitter in enumerate(noise):
                phase = t % len(PRIOR)
                if regime == "announced":
                    mean = PRIOR[phase]
                elif regime == "false-alarm":
                    mean = min(2, PRIOR[phase])
                else:
                    mean = PRIOR[(phase-3) % len(PRIOR)]
                out.writerow((f"{regime}/{seed}", t+1, max(0, mean+jitter), DEMAND[phase], PRIOR[phase]))


if __name__ == "__main__":
    main()
