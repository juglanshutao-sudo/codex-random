"""One-period rates and frozen seven-period plans. All periods are equally spaced."""

from dataclasses import dataclass

METHODS = ('Croston', 'SBA', 'Mean', 'Zero')
SHORTAGE = (1, 4, 9)
ALPHA = 0.2


@dataclass
class Forecaster:
    periods: int = 0
    units: int = 0
    last_sale: int = 0
    size: float = 0.0
    interval: float = 0.0

    def observe(self, units):
        self.periods += 1
        self.units += units
        if units:
            gap = self.periods - self.last_sale
            if self.last_sale:
                self.size += ALPHA * (units - self.size)
                self.interval += ALPHA * (gap - self.interval)
            else:
                self.size, self.interval = units, gap
            self.last_sale = self.periods

    def rates(self):
        croston = self.size / self.interval if self.interval else 0.0
        return (croston, (1 - ALPHA / 2) * croston,
                self.units / self.periods if self.periods else 0.0, 0.0)


def daily_rates(series):
    state = Forecaster()
    for units in series:
        yield state.rates()
        state.observe(units)


def score(series, warmup, *, daily=None, weekly=None):
    """Score complete weeks; retain single-day errors on a partial final week."""
    if type(warmup) is not int or warmup < 0 or len(series) - warmup < 7:
        raise ValueError('至少保留 7 个完整测试日，热身天数须为非负整数')
    if any(type(x) is not int or x < 0 or x > 2**53 - 1 for x in series):
        raise ValueError('需求必须为 0 至 2^53−1 的整数')
    days = len(series) - warmup
    weeks = days // 7
    totals = [dict(method=name, days=days, weeks=weeks, actual=0, bias=0.,
                   mae=0., rate_min=float('inf'), rate_max=0.,
                   week_cost_1=0., week_cost_4=0., week_cost_9=0.)
              for name in METHODS]
    for t, rates in enumerate(daily_rates(series)):
        if t < warmup:
            continue
        start_week = (t - warmup) % 7 == 0 and t + 7 <= len(series)
        if start_week:
            actual_week = sum(series[t:t + 7])
        for row, rate in zip(totals, rates):
            error = rate - series[t]
            row['actual'] += series[t]
            row['bias'] += error
            row['mae'] += abs(error)
            row['rate_min'] = min(row['rate_min'], rate)
            row['rate_max'] = max(row['rate_max'], rate)
            if daily:
                daily(dict(day=t + 1, method=row['method'], forecast=rate, actual=series[t]))
            if start_week:
                plan = 7 * rate
                surplus = max(0., plan - actual_week)
                deficit = max(0., actual_week - plan)
                costs = {f'cost_{weight}': surplus + weight * deficit for weight in SHORTAGE}
                for field, cost in costs.items():
                    row['week_' + field] += cost
                if weekly:
                    weekly(dict(start=t + 1, end=t + 7, method=row['method'],
                                forecast=plan, actual=actual_week, **costs))
    for row in totals:
        for field in ('actual', 'mae', 'bias'):
            row[field] /= days
        for weight in SHORTAGE:
            row[f'week_cost_{weight}'] /= weeks
    return totals
