#!/usr/bin/env python3
"""Plan a finite gauge-block stack for a simple sine bar."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR, localcontext
from functools import reduce
import json
import math
from pathlib import Path
import sys

NM_PER_MM = 10**6
FM_PER_NM = 10**6
MAX_COST_STATES = 240_000
MAX_BAND_HEIGHTS = 60_000
PI = Decimal("3.14159265358979323846264338327950288419716939937510582097494")


def number(value, label, lo, hi):
    if isinstance(value, bool) or not isinstance(value, (str, int, float, Decimal)):
        raise ValueError(f"{label} 需为数值")
    try:
        val = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{label} 需为数值") from exc
    if not val.is_finite() or not lo <= val <= hi or len(val.as_tuple().digits) > 25:
        raise ValueError(f"{label} 超出范围或有效位数超过 25")
    return val


def nm(value, label):
    v = number(value, label, 0, 10_000) * NM_PER_MM
    if v < 1 or v != v.to_integral_value():
        raise ValueError(f"{label} 应为正数，最小单位是 1 nm（0.000001 mm）")
    return int(v)


def integer(value, label, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{label} 需为 {lo} 到 {hi} 之间的整数")
    return value


def fields(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"{label} 要求字段 {keys}")


@dataclass(frozen=True)
class Block:
    name: str
    nm: int
    qty: int
    bound: int


def read_spec(cfg):
    fields(cfg, 'center_mm angle_deg center_bound_nm joint_bound_nm max_blocks inventory', '设置')
    length = nm(cfg['center_mm'], 'center_mm')
    angle = number(cfg['angle_deg'], 'angle_deg', 0, 90)
    center_bound = integer(cfg['center_bound_nm'], 'center_bound_nm', 0, length-1)
    joint_bound = integer(cfg['joint_bound_nm'], 'joint_bound_nm', 0, 10**9)
    limit = integer(cfg['max_blocks'], 'max_blocks', 1, 16)
    if not isinstance(cfg['inventory'], list) or len(cfg['inventory']) > 200:
        raise ValueError('inventory 需为数组，最多 200 种量块')
    inventory = []
    names = set()
    for entry in cfg['inventory']:
        fields(entry, 'id mm qty bound_nm', '量块')
        name = entry['id']
        if not isinstance(name, str) or not name.strip() or len(name) > 64 or not name.isprintable() or name in names:
            raise ValueError('量块 id 须为唯一、非空的可打印文字，最长 64 字符')
        names.add(name)
        height = nm(entry['mm'], 'mm')
        qty = integer(entry['qty'], 'qty', 0, 10**6)
        bound = integer(entry['bound_nm'], 'bound_nm', 0, height-1)
        if qty and height <= length:
            inventory.append(Block(name, height, min(qty, limit), bound))
    return length, angle, center_bound, joint_bound, limit, inventory


def height_at_angle(length, angle):
    """Return the theoretical height in nanometres at working precision."""
    with localcontext() as ctx:
        ctx.prec = 70
        x = PI * angle / 180
        if angle == 90:
            sine = Decimal(1)
        elif angle == 30:
            sine = Decimal('0.5')
        else:
            term = sine = x
            for j in range(1, 60):
                term *= -x*x / ((2*j)*(2*j+1))
                sine += term
                if abs(term) < Decimal('1e-66'):
                    break
        return sine * length


def target_height_fm(length, angle):
    with localcontext() as ctx:
        ctx.prec = 55
        return int((height_at_angle(length, angle) * FM_PER_NM).to_integral_value())


class Reachability:
    """Suffix tables of exact heights for exactly k blocks, in common-grid units."""
    def __init__(self, blocks, length, limit):
        self.step = reduce(math.gcd, (b.nm for b in blocks), 0) or 1
        # At most K of these positive pieces can contribute, even for a long bar.
        stock = sorted((b.nm for b in blocks for _ in range(b.qty)), reverse=True)
        cap = min(length, sum(stock[:limit])) // self.step
        self.cap = cap
        self.limit = min(limit, len(stock))
        self.dense = (cap + 1) * (len(blocks)+1) * (self.limit+1) <= 8*40*1024**2
        self.blocks = blocks
        self.uniform_bounds = len({b.bound for b in blocks}) <= 1
        self.minima = {}
        self.tables = [None] * (len(blocks)+1)
        last = [0 if self.dense else frozenset() for _ in range(self.limit+1)]
        last[0] = 1 if self.dense else frozenset([0])
        self.tables[-1] = last
        mask = (1 << (cap+1))-1 if self.dense else None
        occupied = 1
        for i in range(len(blocks)-1, -1, -1):
            b = blocks[i]
            shift = b.nm // self.step
            nxt = self.tables[i+1]
            current = list(nxt)
            for k in range(1, self.limit+1):
                dest = nxt[k] if self.dense else set(nxt[k])
                for take in range(1, min(b.qty, k, cap//shift)+1):
                    offset = take * shift
                    src = nxt[k-take]
                    if self.dense:
                        dest |= (src << offset) & mask
                    else:
                        dest.update(h+offset for h in src if h+offset <= cap)
                        if occupied + len(dest) > 450_000:
                            raise ValueError('库存搜索超过稀疏表的 450000 状态上限，请减小 max_blocks 或缩小库存')
                current[k] = dest if self.dense else frozenset(dest)
                if not self.dense:
                    occupied += len(dest)
            self.tables[i] = current

    def neighbors(self, k, target_fm):
        values = self.tables[0][k]
        if not values:
            return []
        scale = self.step * FM_PER_NM
        # Strict lower/upper neighbors remain meaningful even for an exact hit.
        low_end = min((target_fm-1)//scale, self.cap)
        high_start = min(target_fm//scale+1, self.cap+1)
        middle, rem = divmod(target_fm, scale)
        if self.dense:
            lower = (values & ((1 << (low_end+1))-1)).bit_length()-1
            above = values >> high_start
            upper = high_start+(above & -above).bit_length()-1 if above else None
            matched = not rem and middle <= self.cap and (values >> middle) & 1
        else:
            lower = max((v for v in values if v <= low_end), default=-1)
            upper = min((v for v in values if v >= high_start), default=None)
            matched = not rem and middle in values
        return [v for v in (lower, middle if matched else None, upper)
                if v is not None and v >= 0]

    def transitions(self, i, k, units):
        b = self.blocks[i]
        step = b.nm // self.step
        for take in range(min(b.qty, k, units//step), -1, -1):
            rest = units-take*step
            possibilities = self.tables[i+1][k-take]
            exists = ((possibilities >> rest) & 1) if self.dense else rest in possibilities
            if exists:
                yield take, rest

    def stacks(self, i, k, units):
        if k == 0:
            if units == 0:
                yield ()
            return
        for take, rest in self.transitions(i, k, units):
            for tail in self.stacks(i+1, k-take, rest):
                yield (self.blocks[i],)*take + tail

    def minimum_bound(self, i, k, units):
        if k == 0:
            return (0, 0)
        key = (i, k, units)
        if key in self.minima:
            return self.minima[key]
        best = None
        for take, rest in self.transitions(i, k, units):
            tail_cost, _ = self.minimum_bound(i+1, k-take, rest)
            cost = self.blocks[i].bound*take + tail_cost
            if best is None or cost < best[0]:
                best = (cost, take)
        if len(self.minima) >= MAX_COST_STATES:
            raise ValueError(f'公差择优搜索超过 {MAX_COST_STATES} 个子问题，请缩小库存或 max_blocks')
        self.minima[key] = best
        return best

    def tightest(self, k, units):
        if self.uniform_bounds:
            return next(self.stacks(0, k, units))
        parts = []
        for i, b in enumerate(self.blocks):
            if k == 0:
                break
            _, take = self.minimum_bound(i, k, units)
            parts.extend([b]*take)
            units -= take*(b.nm//self.step)
            k -= take
        return tuple(parts)

    def heights_in_band(self, k, low_nm, high_nm):
        low = max(0, (low_nm+self.step-1)//self.step)
        high = min(self.cap, high_nm//self.step)
        if low > high:
            return
        values = self.tables[0][k]
        if self.dense:
            # Stream bytes so visiting a high set bit does not copy the whole grid.
            width = high-low+1
            band = (values >> low) & ((1 << width)-1)
            for index, byte in enumerate(band.to_bytes((band.bit_length()+7)//8, 'little')):
                while byte:
                    first = byte & -byte
                    yield low + index*8 + first.bit_length()-1
                    byte ^= first
        else:
            yield from (v for v in values if low <= v <= high)


def describe_stack(stack, h, length, angle, center_bound, joint_bound):
    bound = sum(b.bound for b in stack) + max(0, len(stack)-1) * joint_bound
    low_ratio = (h-bound)/(length+center_bound)
    high_ratio = (h+bound)/(length-center_bound)
    nominal = 30.0 if 2*h == length else math.degrees(math.asin(h/length))
    lo = 30.0 if 2*(h-bound) == length+center_bound else math.degrees(math.asin(max(0, low_ratio)))
    hi = 30.0 if 2*(h+bound) == length-center_bound else math.degrees(math.asin(min(1, high_ratio)))
    return {'pieces': [b.name for b in stack], 'height_nm': h, 'height_bound_nm': bound,
            'angle_deg': nominal, 'signed_angle_error_arcsec': (nominal-float(angle))*3600,
            'angle_interval_deg': [lo, hi],
            'worst_angle_error_arcsec': max(abs(lo-float(angle)), abs(hi-float(angle)))*3600,
            'interval_domain_clipped': low_ratio < 0 or high_ratio > 1}


def within_tolerance(table, length, angle, cb, jb, tolerance):
    # The whole input box must be physically valid, including at the 90° endpoint.
    with localcontext() as ctx:
        ctx.prec = 55
        low_angle = max(Decimal(0), angle-tolerance/3600)
        high_angle = min(Decimal(90), angle+tolerance/3600)
        low = int(height_at_angle(length+cb, low_angle).to_integral_value(rounding=ROUND_CEILING))
        high = int(height_at_angle(length-cb, high_angle).to_integral_value(rounding=ROUND_FLOOR))
        if low_angle > 0:
            low = max(1, low)
        if high_angle < 90:
            high = min(length-cb-1, high)
    report = {'requested_arcsec': str(tolerance), 'height_box_nm':[low, high],
              'heights_examined': 0, 'status':'unattainable', 'stack': None}
    for k in range(table.limit+1):
        best = None
        for units in table.heights_in_band(k, low, high):
            report['heights_examined'] += 1
            if report['heights_examined'] > MAX_BAND_HEIGHTS:
                raise ValueError(f'允差带搜索超过 {MAX_BAND_HEIGHTS} 个可达高度，请缩小允差或 max_blocks')
            h = units*table.step
            s = describe_stack(table.tightest(k, units), h, length, angle, cb, jb)
            b = s['height_bound_nm']
            if h-b < low or h+b > high:
                continue
            score = (s['worst_angle_error_arcsec'], abs(s['signed_angle_error_arcsec']), h)
            if best is None or score < best[0]:
                best = (score, s)
        if best is not None:
            report.update(status='met', stack=best[1])
            break
    return report


def plan(cfg, samples=4, tolerance_arcsec=None):
    integer(samples, 'samples', 1, 200)
    length, angle, cb, jb, limit, blocks = read_spec(cfg)
    tolerance = (None if tolerance_arcsec is None else
                 number(tolerance_arcsec, 'tolerance_arcsec', 0, 324000))
    target = target_height_fm(length, angle)
    table = Reachability(blocks, length, limit)
    rows = []
    max_below_target = True
    for k in range(table.limit+1):
        candidates = table.neighbors(k, target)
        if not candidates:
            continue
        residuals = {u: abs(u*table.step*FM_PER_NM-target) for u in candidates}
        if any(u*table.step*FM_PER_NM >= target for u in candidates):
            max_below_target = False
        error = min(residuals.values())
        best = [u for u in candidates if residuals[u] == error]
        bracket = []
        representatives = {}
        for units in candidates:
            h = units * table.step
            delta = h*FM_PER_NM-target
            side = 'below' if delta < 0 else 'above' if delta > 0 else 'matched'
            parts = table.tightest(k, units)
            representatives[units] = parts
            bracket.append(dict(describe_stack(parts, h, length, angle, cb, jb),
                                side=side, signed_height_error_fm=delta))

        # Reserve the first positions for minimum-error-bound witnesses, even
        # when many earlier inventory entries build the same nominal height.
        choices = [describe_stack(representatives[u], u*table.step, length, angle, cb, jb)
                   for u in best[:samples]]
        more = len(best) > samples
        for units in best:
            if more:
                break
            for parts in table.stacks(0, k, units):
                if parts == representatives[units]:
                    continue
                if len(choices) == samples:
                    more = True
                    break
                choices.append(describe_stack(parts, units*table.step, length, angle, cb, jb))
        rows.append({'count': k, 'bracket': bracket, 'abs_height_error_fm': error,
                     'nearest_heights_nm':[u*table.step for u in best],
                     'stacks': choices, 'more_stacks': more})
    pick = min(rows, key=lambda r: (r['abs_height_error_fm'], r['count']))
    if pick['abs_height_error_fm'] == 0:
        status = 'target_matched'
    elif len(rows) == 1:
        status = 'no_positive_stack'
    elif max_below_target:
        status = 'above_available_height'
    else:
        status = 'between_reachable_heights'
    options = [s for row in rows for s in row['bracket']]
    height_choice = min(options, key=lambda s: (abs(s['signed_height_error_fm']), len(s['pieces'])))
    angle_choice = min(options, key=lambda s: (abs(s['signed_angle_error_arcsec']), len(s['pieces'])))
    tolerance_report = (None if tolerance is None else
                        within_tolerance(table, length, angle, cb, jb, tolerance))
    return {'tolerance': tolerance_report, 'height_choice': height_choice, 'angle_choice': angle_choice, 'status': status, 'target_height_fm': target, 'recommended_count': pick['count'],
            'search': 'bitset' if table.dense else 'sparse', 'by_count': rows}


STATUS = {'target_matched':'目标堆高已匹配（按 1 fm 比较）',
          'no_positive_stack':'库存中没有几何上可用的正高度堆叠',
          'above_available_height':'目标超过当前库存和块数限制下的最高可用堆高',
          'between_reachable_heights':'目标落在可用堆高之间'}


def render(result):
    print(f"目标堆高 {result['target_height_fm']/10**12:.12f} mm   {STATUS[result['status']]}")
    print("块数    堆高 / mm        与目标角差 / 角秒     模型角度范围 / °       量块编号")
    for row in result['by_count']:
        star = '*' if row['count'] == result['recommended_count'] else ' '
        for s in row['stacks']:
            lo, hi = s['angle_interval_deg']
            mark = '（区间触及几何域外）' if s['interval_domain_clipped'] else ''
            print(f"{star}{row['count']:>2}   {s['height_nm']/NM_PER_MM:>12.6f}    "
                  f"{s['signed_angle_error_arcsec']:+14.5f}     [{lo:.8f}, {hi:.8f}]{mark}   "
                  + (' + '.join(s['pieces']) or '空堆'))
        if row['more_stacks']:
            print('       仍有并列组合。使用 --samples 展开更多。')
    print('* 为最小堆高偏差下的最少块数。')
    print('逐块数的目标邻域（堆高 mm，名义角差 ″）')
    labels = {'below':'下侧', 'above':'上侧', 'matched':'命中'}
    for row in result['by_count']:
        parts = [f"{labels[s['side']]} {s['height_nm']/NM_PER_MM:.6f} ({s['signed_angle_error_arcsec']:+.4f}″)"
                 for s in row['bracket']]
        print(f"  {row['count']} 块  " + '  /  '.join(parts))
    for key, label in [('height_choice','按堆高最近'), ('angle_choice','按名义角最近')]:
        s = result[key]
        print(f"{label}  {s['height_nm']/NM_PER_MM:.6f} mm  {s['angle_deg']:.8f}°  "
              + (' + '.join(s['pieces']) or '空堆'))


    tol = result['tolerance']
    if tol:
        print(f"目标角允差 ±{tol['requested_arcsec']}″，检查 {tol['heights_examined']} 个可达高度。")
        if tol['stack'] is None:
            print('给定库存及块数限制内，没有整个误差区间都满足允差的组合。')
        else:
            s = tol['stack']
            pieces = ' + '.join(s['pieces']) or '空堆'
            print(f"允差内最少 {len(s['pieces'])} 块  {pieces}  "
                  f"最坏角差 {s['worst_angle_error_arcsec']:.5f}″")


def unique_keys(items):
    obj = {}
    for key, value in items:
        if key in obj:
            raise ValueError(f'重复的 JSON 字段 {key!r}')
        obj[key] = value
    return obj


def main():
    parser = argparse.ArgumentParser(description='有限量块库存的正弦规配组与角度误差计算')
    parser.add_argument('input', type=Path, help='UTF-8 JSON 设置与库存')
    parser.add_argument('--json', action='store_true', help='输出结构化报告')
    parser.add_argument('--samples', type=int, default=4, help='各块数最多展示的并列组合（1–200）')
    parser.add_argument('--tolerance-arcsec', metavar='角秒', help='筛选整个误差区间均在目标角允差内的配组')
    args = parser.parse_args()
    try:
        settings = json.loads(args.input.read_text(encoding='utf-8'), parse_float=Decimal,
                              object_pairs_hook=unique_keys)
        result = plan(settings, args.samples, args.tolerance_arcsec)
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'输入或搜索失败：{err}\n')
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        render(result)


if __name__ == '__main__':
    main()
