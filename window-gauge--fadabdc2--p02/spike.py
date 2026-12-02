"""V0 feasibility case: change window width after a sharp deterministic transition."""
import csv
import sys
from gauge import METHODS, PaneSampler, quantiles, rank_error


def main(out):
    sims = [PaneSampler(name, 128, 8, 512, 19) for name in METHODS]
    seen = []
    rows = csv.writer(out, lineterminator='\n')
    rows.writerow(('n', 'width', 'method', 'exact_p90', 'estimate', 'rank_error', 'active', 'held'))
    for t in range(760):
        x = (t % 19) + (100 if t >= 630 else 0)
        seen.append(x)
        for s in sims:
            s.add(x)
        if t in (620, 640, 660, 680, 710, 740):
            for width in (49, 241, 512):
                truth = sorted(seen[-width:])
                for s in sims:
                    active = s.active(width)
                    estimate, = quantiles(active, (90,))
                    rows.writerow((t+1, width, s.method, truth[(90*width+99)//100 - 1],
                                   estimate, rank_error(truth, estimate, 90), len(active), s.held))


if __name__ == '__main__':
    main(sys.stdout)
