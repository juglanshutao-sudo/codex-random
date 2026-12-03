"""Expected cost and accepted replacements for each feasible beginning-of-day order."""
import math

from model import check_probs, cost_surface


def fee_value(value):
    if type(value) not in (float,int) or not math.isfinite(value) or value < 0:
        raise ValueError("substitution cost must be finite and nonnegative")
    return value


def order_lines(probs, shelf):
    a,b,u,v = check_probs(probs)
    base = cost_surface(probs,shelf)
    prev = {stock:0.0 for stock in base}
    for _ in range(shelf.slots):
        nxt = {}
        for x,y in base:
            a_to_b = a*u if y and not x else 0.0
            b_to_a = b*v if x and not y else 0.0
            sell_a = (a if x else 0.0) + b_to_a
            sell_b = (b if y else 0.0) + a_to_b
            expected = a_to_b+b_to_a+(1-sell_a-sell_b)*prev[x,y]
            if x:
                expected += sell_a*prev[x-1,y]
            if y:
                expected += sell_b*prev[x,y-1]
            nxt[x,y] = expected
        prev = nxt
    return {stock:(cost,prev[stock]) for stock,cost in base.items()}


def order_at(lines, fee):
    fee_value(fee)
    def key(stock):
        base, swaps = lines[stock]
        return base+fee*swaps, sum(stock), stock
    return min(lines,key=key)


def frontier(lines, maximum):
    """Compute the intervals on which every line is below all others."""
    fee_value(maximum)
    segments = []
    for stock,(base,swaps) in lines.items():
        lo,hi = 0,maximum
        for other,(other_base,other_swaps) in lines.items():
            if other == stock:
                continue
            slope = swaps-other_swaps
            bound = other_base-base
            if slope > 0:
                hi = min(hi,bound/slope)
            elif slope < 0:
                lo = max(lo,bound/slope)
            elif bound < 0:
                hi = -1
            if lo > hi:
                break
        # Isolated ties have no positive-width interval. Tie points are shared endpoints.
        if hi-lo > 1e-12:
            segments.append((lo,hi,stock,base,swaps))
    return sorted(segments)


def prices(raw):
    result = sorted(set(fee_value(float(v)) for v in raw.split(",")))
    if not result or result[0] != 0 or result[-1] <= 0:
        raise ValueError("fees must include 0 and at least one positive value")
    return result
