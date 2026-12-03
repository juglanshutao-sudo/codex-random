"""Exact bit budgets for uniform dice. CLI requires only the Python standard library."""
import argparse
import json
from fractions import Fraction


def tail(n, depth, method):
    """Probability that a fresh draw has consumed depth bits and still needs more."""
    if n == 1:
        return Fraction(0)
    if method == 'fdr':
        scale = 1 << depth
        return Fraction(scale % n, scale)
    k = (n - 1).bit_length()
    width = 1 << k
    return Fraction(width - n, width) ** (depth // k)


def trace(n, budget, bits, method):
    width, code = 1, 0
    steps = []
    face = 0 if n == 1 else None
    for bit in bits[:budget]:
        if face is not None:
            break
        width *= 2
        code = 2 * code + int(bit)
        step = dict(bit=bit, depth=len(steps) + 1, expanded_width=width, expanded_code=code)
        action = '继续'
        if width >= n:
            if code < n:
                action, face = '取面', code
            elif method == 'fdr':
                width -= n
                code -= n
                action = '回收'
            else:
                width, code = 1, 0
                action = '整块重抽'
        steps.append(dict(**step, action=action, width=width, code=code))
    if face is not None:
        status = '已停止'
    elif len(steps) == budget:
        status = '预算用尽'
    else:
        status = '位串用尽'
    return dict(status=status, face=face, used=len(steps), unused=bits[len(steps):], steps=steps)


def distribution(n, budget, method):
    tails = [tail(n, b, method) for b in range(budget + 1)]
    one_face = (1 - tails[-1]) / n
    capped = sum(tails[:-1], Fraction(0))
    k = (n - 1).bit_length()
    base = Fraction(k * (1 << k), n)
    if method == 'block':
        low = high = base
    else:
        low = capped + tails[-1]
        # Beyond b=B the residue is bounded by n-1; sum the geometric envelope.
        extra = Fraction(n - 1, 1 << budget) if tails[-1] else 0
        high = min(low + extra, base)
    return dict(method=method, timeout=tails[-1], faces=[one_face] * n,
                stopped_by_depth=[1 - tails[0]] + [a - b for a, b in zip(tails, tails[1:])],
                capped_bits=capped, expected_low=low, expected_high=high)


def fdr_cycle(n, limit):
    """Sum the preperiod plus a geometric series, or stop at the state budget."""
    positions = {}
    residue = 1 % n
    total = Fraction(0)
    depth = 0
    while residue and residue not in positions and depth < limit:
        positions[residue] = (depth, total)
        total += Fraction(residue, 1 << depth)
        residue = (2 * residue) % n
        depth += 1
    if not residue:
        return dict(status='finite', states=depth, prefix=depth, period=0, mean=total)
    if residue in positions:
        start, prefix_sum = positions[residue]
        period = depth - start
        mean = prefix_sum + (total - prefix_sum) / (1 - Fraction(1, 1 << period))
        return dict(status='periodic', states=depth, prefix=start, period=period, mean=mean)
    return dict(status='limit', states=depth, prefix=None, period=None, mean=None)


def analyze(n, budget, bits, cycle_limit=64):
    if type(n) != int or not 1 <= n <= 64:
        raise ValueError('面数 n 须为 1 至 64 的整数')
    if type(budget) != int or not 0 <= budget <= 256:
        raise ValueError('预算 B 须为 0 至 256 的整数')
    if not isinstance(bits, str) or any(bit not in '01' for bit in bits):
        raise ValueError('演示位串只接受 0 和 1')
    if type(cycle_limit) != int or not 0 <= cycle_limit <= 64:
        raise ValueError('周期搜索上限须为 0 至 64 的整数')
    results = {}
    for method in ('block', 'fdr'):
        item = distribution(n, budget, method)
        item['trace'] = trace(n, budget, bits, method)
        results[method] = item
    base = results['block']['expected_low']
    fdr = results['fdr']
    saving = [base - fdr['expected_high'], base - fdr['expected_low']]
    cycle = fdr_cycle(n, cycle_limit)
    exact = cycle['mean']
    gain = base - exact if exact is not None else None
    return dict(n=n, budget=budget, bits=bits, methods=results, cycle=cycle,
                exact_saved_bits=gain, exact_saved_fraction=gain / base if gain is not None and base else None,
                saved_bits=saving,
                saved_fraction=[s / base for s in saving] if base else None)


def describe(report):
    print(f"公平位账本  |  {report['n']} 面 · 预算 {report['budget']} 位 · 面号从 0 起")
    for method, item in report['methods'].items():
        print('\n' + {'block': '整块拒绝', 'fdr': '余区间回收（FDR）'}[method])
        print(f"逾时概率 {item['timeout']}  |  预算内每一面的无条件概率 {item['faces'][0]}")
        print(f"截断平均 {item['capped_bits']} 位  |  完整平均位数 ∈ [{item['expected_low']}, {item['expected_high']}]")
        print('恰在各深度停止（深度=概率，略去零项）',
              ' '.join(f'{b}={p}' for b, p in enumerate(item['stopped_by_depth']) if p) or '无')
        replay = item['trace']
        for s in replay['steps']:
            print(f"  {s['depth']:3}  读 {s['bit']}  候选 {s['expanded_code']} / 区间长 {s['expanded_width']}"
                  f"  {s['action']}  →  值 {s['code']} / 长 {s['width']}")
        print(f"轨迹 {replay['status']} · 总计读 {replay['used']} 位 · 面号 {replay['face'] if replay['face'] is not None else '—'}"
              f" · 未读后缀 {replay['unused'] or '∅'}")
    cycle = report['cycle']
    if cycle['status'] == 'limit':
        print(f"\n已检查 {cycle['states']} 个余数状态，周期尚未闭合。以下为有证据的区间。")
    else:
        print(f"\n完整平均的精确值：回收 {cycle['mean']} 位，整块 {report['methods']['block']['expected_low']} 位。")
        print(f"余数序列：前段 {cycle['prefix']} 项，周期 {cycle['period']} 项（0 表示到零）。")
        exact_gain = report['exact_saved_fraction']
        if exact_gain is not None:
            print(f"精确节省 {report['exact_saved_bits']} 位，占基线 {exact_gain}（约 {100*float(exact_gain):.6f}%）。")
    lo, hi = report['saved_bits']
    gain = report['saved_fraction']
    print(f'按预算截断估计，每个完整输出节省 [{lo}, {hi}] 位')
    if gain is None:
        print('两者均耗 0 位，比例无定义。')
    else:
        print(f'节省比例（近似显示） {100 * float(gain[0]):.6f}% 至 {100 * float(gain[1]):.6f}%')


def main():
    parser = argparse.ArgumentParser(description='比较公平独立位生成单个均匀整数的成本和超预算概率')
    parser.add_argument('n', type=int, help='面数（1–64），面编号从 0 开始')
    parser.add_argument('budget', type=int, help='最多读取的位数（0–256）')
    parser.add_argument('--bits', default='', help='演示位串，停止时保留未消费的后缀')
    parser.add_argument('--cycle-limit', type=int, default=64, help='最多检查多少个余数状态（0–64，默认 64）')
    parser.add_argument('--json', action='store_true', help='输出精确分数和逐面分布')
    args = parser.parse_args()
    try:
        report = analyze(args.n, args.budget, args.bits, args.cycle_limit)
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(report, default=str, ensure_ascii=False, indent=2))
    else:
        describe(report)


if __name__ == '__main__':
    main()
