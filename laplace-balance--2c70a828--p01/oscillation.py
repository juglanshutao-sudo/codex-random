"""Measure signed errors across orders and bracket sign changes on a fixed sine time grid."""
import argparse
from decimal import Decimal as D, localcontext
import json

from laplace import METHODS, point, save_json


ORDERS = (32, 40, 48)
GRID = tuple(D('5.5') + D(i) / 20 for i in range(41))
TOLERANCE = D('1e-6')


def compare(t, order, digits):
    row = point('sine', str(t), order, digits)
    with localcontext() as ctx:
        ctx.prec = 200
        analytic = D(row['truth'])
        baseline = D(row['replay_150'])
        approx = baseline - analytic
        methods = {}
        for name in METHODS:
            estimate = D(row['methods'][name]['estimate'])
            arithmetic = estimate - baseline
            total = estimate - analytic
            if abs(approx) > 10 * abs(arithmetic):
                dominant = 'approximation'
            elif abs(arithmetic) > 10 * abs(approx):
                dominant = 'arithmetic'
            else:
                dominant = 'mixed'
            methods[name] = {
                'arithmetic_signed': str(arithmetic), 'total_signed': str(total),
                'dominant': dominant, 'opposite_signs': arithmetic * approx < 0,
                'within_tolerance': abs(total) <= TOLERANCE,
            }
        return {'time': str(t), 'order': order, 'approximation_signed': str(approx), 'methods': methods}


def crossing_brackets(grid, digits):
    """Only bracket zeros witnessed by exact sampled zeros or a change of sign."""
    result = []
    order = grid[0]['order']
    for row in grid:
        if D(row['approximation_signed']) == 0:
            result.append({'left': row['time'], 'right': row['time'], 'left_error': '0', 'right_error': '0'})
    for a, b in zip(grid, grid[1:]):
        ea, eb = D(a['approximation_signed']), D(b['approximation_signed'])
        if ea * eb >= 0:
            continue
        left, right = D(a['time']), D(b['time'])
        while right - left > D('1e-12'):
            mid = (left + right) / 2
            error = D(compare(mid, order, digits)['approximation_signed'])
            if not error:
                left = right = mid
                ea = eb = error
                break
            if error * ea < 0:
                right, eb = mid, error
            else:
                left, ea = mid, error
        result.append({'left': str(left), 'right': str(right),
                       'left_error': str(ea), 'right_error': str(eb)})
    return sorted(result, key=lambda item: D(item['left']))


def run(digits=100):
    rows = []
    orders = []
    for order in ORDERS:
        grid = [compare(t, order, digits) for t in GRID]
        rows.extend(grid)
        methods = {}
        for name in METHODS:
            cells = [row['methods'][name] for row in grid]
            worst = max(grid, key=lambda row: D(row['methods'][name]['total_signed']).copy_abs())
            methods[name] = {
                'within_tolerance': sum(c['within_tolerance'] for c in cells),
                'opposite_signs': sum(c['opposite_signs'] for c in cells),
                'dominance_counts': {kind: sum(c['dominant'] == kind for c in cells)
                                     for kind in ('approximation', 'arithmetic', 'mixed')},
                'worst_time': worst['time'], 'worst_abs_error': str(D(worst['methods'][name]['total_signed']).copy_abs()),
            }
        orders.append({'order': order, 'grid_points': len(grid), 'methods': methods,
                       'crossings': crossing_brackets(grid, digits)})
    witness = [compare(D('6.4961854'), order, digits) for order in ORDERS]
    return {'purpose': 'post-review sensitivity study', 'tolerance': str(TOLERANCE),
            'decimal_digits': digits, 'orders': orders, 'grid': rows,
            'review_selected_witness': witness}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--digits', type=int, default=100, help='16–120 (default 100)')
    parser.add_argument('--out', help='write complete JSON; otherwise print the per-order summary')
    args = parser.parse_args()
    try:
        data = run(args.digits)
        if args.out:
            save_json(data, args.out)
        else:
            print(json.dumps(data['orders'], indent=2))
    except (ValueError, OSError) as error:
        parser.exit(2, f'input/output error: {error}\n')


if __name__ == '__main__':
    main()
