"""Half-mm ticks, exhaustive roll-order experiment. Run before the application."""
from itertools import permutations
import json

def check(drop, repeat, header, initial, target, count, limit):
    cuts = list(range(count))
    def place(order):
        end = 0
        starts = {}
        for p in order:
            phase = (target + p * (repeat // 2) - header - initial) % repeat
            start = end + (phase - end) % repeat
            starts[p] = start
            end = start + drop
        assert all((starts[i+1] - starts[i]) % repeat == repeat // 2 for i in range(count-1))
        return end, order, starts
    end, order, starts = min(map(place, permutations(cuts)))
    assert end <= limit and end > limit - 2
    return dict(unit='half mm', hanging_order_end=place(cuts)[0], best_end=end, cut_order=[i+1 for i in order], start_by_hung_id=starts, exact_fit=True, one_mm_short_fits=False)

if __name__ == '__main__':
    # 4 x 2600 mm, repeat 720 mm. 150 mm header. Roll phase 80, header target 230.
    print(json.dumps(check(5200,1440,300,160,460,4,23200),indent=2))
