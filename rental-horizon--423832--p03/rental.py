"""Exact, discrete-day ski rental experiments. Standard library only."""
import argparse
import csv
from fractions import Fraction as F
from functools import cached_property
from pathlib import Path
import tempfile
import sys

DEFAULT_PRICES = (1, 2, 4, 8, 16, 32)


def cost(price, horizon, threshold):
    """Buy at the start of threshold day, if the season reaches it."""
    if threshold is None or threshold > horizon:
        return horizon
    return price + threshold - 1


def hard_horizons(price):
    """Oblivious input law witnessing the minimax lower bound."""
    q = F(price - 1, price)
    law = {day: q**(day - 1) / price for day in range(1, price)}
    law[2*price - 1] = q**(price - 1)
    return law


class Study:
    def __init__(self, price):
        if not 1 <= price <= 128:
            raise ValueError("purchase price must be an integer from 1 to 128")
        self.price = price
        self.weights = tuple(price**(t-1) * (price-1)**(price-t) for t in range(1, price+1))
        self.total = sum(self.weights)
        self.law = tuple((t, F(w, self.total)) for t, w in enumerate(self.weights, 1))
        self.bound = F(price**price, price**price - (price-1)**price)
        self.det_bound = F(2*price - 1, price)

    def fixed(self, horizon):
        if horizon < 1:
            raise ValueError("horizon must be positive")
        price = self.price
        oracle = min(price, horizon)
        weighted_cost = 0
        breach = 0
        for day, weight in enumerate(self.weights, 1):
            paid = cost(price, horizon, day)
            weighted_cost += weight * paid
            if paid > 2 * oracle:
                breach += weight
        mean = F(weighted_cost, self.total)
        det = cost(price, horizon, price)
        return dict(buy=price, horizon=horizon, oracle=oracle, det_cost=det,
                    det_ratio=F(det, oracle), rand_mean=mean, rand_ratio=mean/oracle,
                    prob_ratio_gt_2=F(breach, self.total))

    @cached_property
    def endpoints(self):
        # In both arms the horizon has the buy-day marginal. Only the pairing changes.
        independent_cost = adaptive_cost = oracle = F(0)
        independent_ratios = adaptive_ratios = deterministic_cost = F(0)
        for day, prob in self.law:
            row = self.fixed(day)
            stopped_cost = cost(self.price, day, day)
            independent_cost += prob * row["rand_mean"]
            independent_ratios += prob * row["rand_ratio"]
            adaptive_cost += prob * stopped_cost
            adaptive_ratios += prob * F(stopped_cost, row["oracle"])
            deterministic_cost += prob * row["det_cost"]
            oracle += prob * row["oracle"]
        return (independent_cost, adaptive_cost, independent_ratios, adaptive_ratios,
                oracle, deterministic_cost)

    def coupling(self, response):
        if not 0 <= response <= 1:
            raise ValueError("response probability must be between 0 and 1")
        independent, adaptive, eor0, eor1, oracle, deterministic = self.endpoints
        mean = (1-response)*independent + response*adaptive
        return dict(buy=self.price, response=response, mean_cost=mean, mean_oracle=oracle,
                    ratio_of_means=mean/oracle, mean_of_ratios=(1-response)*eor0+response*eor1,
                    same_marginal_det_ratio=deterministic/oracle, det_worst=self.det_bound)

    def reactive_deterministic(self, response):
        """Run the stopping rule on the day-B buyer rather than recycling horizons."""
        _, _, _, _, baseline_oracle, baseline_cost = self.endpoints
        stop_cost = cost(self.price, self.price, self.price)
        expected_cost = (1 - response) * baseline_cost + response * stop_cost
        expected_oracle = (1 - response) * baseline_oracle + response * self.price
        return expected_cost / expected_oracle

    def reverse_rank_pairs(self):
        """Pair the low quantiles of T with the high quantiles of H, exactly."""
        left, right = 0, self.price - 1
        supply, demand = self.weights[left], self.weights[right]
        while left < self.price and right >= 0:
            matched = min(supply, demand)
            yield left + 1, right + 1, F(matched, self.total)
            supply -= matched
            demand -= matched
            if not supply:
                left += 1
                if left < self.price:
                    supply = self.weights[left]
            if not demand:
                right -= 1
                if right >= 0:
                    demand = self.weights[right]

    def certificate(self):
        law = hard_horizons(self.price)
        oracle = sum(prob * min(h, self.price) for h, prob in law.items())
        for threshold in [*range(1, 2*self.price), None]:
            mean = sum(prob*cost(self.price,h,threshold) for h, prob in law.items())
            yield dict(buy=self.price, threshold=threshold or "never", mean_cost=mean,
                       mean_oracle=oracle, ratio_of_means=mean/oracle,
                       slack=mean/oracle-self.bound)

    def crossover(self):
        """Intersection with the deterministic worst-case benchmark, if identifiable."""
        if self.price == 1:
            return None
        independent = self.coupling(F(0))["ratio_of_means"]
        adaptive = self.coupling(F(1))["ratio_of_means"]
        return (self.det_bound - independent) / (adaptive - independent)


def csv_write(path, rows):
    iterator = iter(rows)
    first = next(iterator)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=first.keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(iterator)


def export(prices, dest):
    if dest.exists():
        raise ValueError(f"choose a new output directory ({dest} already exists)")
    studies = [Study(price) for price in prices]
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rental-", dir=dest.parent) as temp:
        folder = Path(temp)/"result"
        folder.mkdir()
        csv_write(folder/"fixed.csv", (s.fixed(h) for s in studies for h in range(1,2*s.price+1)))
        csv_write(folder/"purchase.csv", (dict(buy=s.price, day=t, prob=p, stopped_cost=cost(s.price,t,t),
                                               stopped_oracle=t) for s in studies for t,p in s.law))
        csv_write(folder/"hard_inputs.csv", (dict(buy=s.price,horizon=h,prob=p)
                                            for s in studies for h,p in hard_horizons(s.price).items()))
        csv_write(folder/"certificate.csv", (row for s in studies for row in s.certificate()))
        csv_write(folder/"coupling.csv", (s.coupling(F(i,8)) for s in studies for i in range(9)))
        csv_write(folder/"summary.csv", (dict(buy=s.price, oblivious=s.bound, det_worst=s.det_bound,
                                              adaptive=s.coupling(F(1))["ratio_of_means"],
                                              crossover=s.crossover()) for s in studies))
        folder.rename(dest)


def number(x):
    return f"{float(x):.6f}"


def inspect(price, horizon, response):
    study = Study(price)
    fixed = study.fixed(horizon)
    mix = study.coupling(response)
    print(f"Rent 1/day · buy {price} · season {horizon} day(s)")
    print(f"Offline optimum {fixed['oracle']} | day-{price} policy {fixed['det_cost']} | "
          f"randomized mean {number(fixed['rand_mean'])}")
    print(f"Fixed season  E[cost]/OPT = {number(fixed['rand_ratio'])}  "
          f"P(cost > 2 OPT) = {number(fixed['prob_ratio_gt_2'])}")
    print(f"Matched endpoint experiment  response probability {response}")
    print(f"E[cost]/E[OPT] = {number(mix['ratio_of_means'])}  "
          f"E[cost/OPT] = {number(mix['mean_of_ratios'])}")
    print(f"Break-even policy on matched marginal = {number(mix['same_marginal_det_ratio'])}  "
          f"deterministic worst-case benchmark = {number(study.det_bound)}")
    print("Break-even policy with seasons regenerated on its own purchase = "
          + number(study.reactive_deterministic(response)))
    threshold = study.crossover()
    crossing = "coincident for every response probability" if threshold is None else number(threshold)
    print(f"Benchmark crossover = {crossing}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    view = sub.add_parser("inspect", help="compare a fixed season with a matched-marginal experiment")
    view.add_argument("--buy", type=int, default=8)
    view.add_argument("--horizon", type=int, default=4)
    view.add_argument("--response", default="1", help="fraction of seasons ended on purchase, e.g. 1/2")
    batch = sub.add_parser("experiment", help="write six exact CSV tables into a new directory")
    batch.add_argument("--prices", default=",".join(map(str, DEFAULT_PRICES)), help="comma-separated integers 1..128")
    batch.add_argument("--out", type=Path, required=True)
    pair = sub.add_parser("pair", help="export an exact reverse-rank coupling and compare costs")
    pair.add_argument("--buy", type=int, default=8)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            inspect(args.buy, args.horizon, F(args.response))
        elif args.command == "pair":
            study = Study(args.buy)
            paid = optimum = F(0)
            print("buy_day,horizon,probability,paid,oracle")
            for day, horizon, probability in study.reverse_rank_pairs():
                charge = cost(study.price, horizon, day)
                paid += charge * probability
                optimum += horizon * probability
                print(f"{day},{horizon},{probability},{charge},{horizon}")
            print(f"reverse-rank={paid/optimum} independent={study.bound} "
                  f"stop-on-buy={study.coupling(F(1))['ratio_of_means']}", file=sys.stderr)
        else:
            prices = tuple(map(int, args.prices.split(",")))
            if len(set(prices)) != len(prices):
                raise ValueError("prices must be distinct")
            export(prices, args.out)
            print(f"Wrote exact tables for {len(prices)} price(s) to {args.out}")
    except (ValueError, ZeroDivisionError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
