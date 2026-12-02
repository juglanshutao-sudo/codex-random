#!/usr/bin/env python3
"""Plan a finite gauge-block stack for a simple sine bar."""
import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from functools import reduce
import json
import math
from pathlib import Path
import sys

NM_PER_MM = 10**6
FM_PER_NM = 10**6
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


def target_height_fm(length, angle):
    """Round the theoretical height to the nearest femtometre, ties to even."""
    with localcontext() as ctx:
        ctx.prec = 55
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
                if abs(term) < Decimal('1e-55'):
                    break
        return int((sine * length * FM_PER_NM).to_integral_value())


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
        pivot = min(target_fm // scale, self.cap)
        if self.dense:
            lower = (values & ((1 << (pivot+1))-1)).bit_length()-1
            above = values >> (pivot+1)
            upper = pivot + (above & -above).bit_length() if above else None
        else:
            lower = max((v for v in values if v <= pivot), default=-1)
            upper = min((v for v in values if v > pivot), default=None)
        return [v for v in (lower, upper) if v is not None and v >= 0]

    def stacks(self, i, k, units):
        if k == 0:
            if units == 0:
                yield ()
            return
        if i == len(self.blocks):
            return
        b = self.blocks[i]
        step = b.nm // self.step
        for take in range(min(b.qty, k, units//step), -1, -1):
            rest = units-take*step
            possibilities = self.tables[i+1][k-take]
            exists = ((possibilities >> rest) & 1) if self.dense else rest in possibilities
            if exists:
                for tail in self.stacks(i+1, k-take, rest):
                    yield (b,)*take + tail


def describe_stack(stack, h, length, angle, center_bound, joint_bound):
    bound = sum(b.bound for b in stack) + max(0, len(stack)-1) * joint_bound
    low_ratio = (h-bound)/(length+center_bound)
    high_ratio = (h+bound)/(length-center_bound)
    nominal = math.degrees(math.asin(h/length))
    lo = math.degrees(math.asin(max(0, low_ratio)))
    hi = math.degrees(math.asin(min(1, high_ratio)))
    return {'pieces': [b.name for b in stack], 'height_nm': h, 'height_bound_nm': bound,
            'angle_deg': nominal, 'signed_angle_error_arcsec': (nominal-float(angle))*3600,
            'angle_interval_deg': [lo, hi],
            'interval_domain_clipped': low_ratio < 0 or high_ratio > 1}


def plan(cfg, samples=4):
    integer(samples, 'samples', 1, 200)
    length, angle, cb, jb, limit, blocks = read_spec(cfg)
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
        choices = []
        more = False
        for units in best:
            for parts in table.stacks(0, k, units):
                if len(choices) == samples:
                    more = True
                    break
                choices.append(describe_stack(parts, units*table.step, length, angle, cb, jb))
            if more:
                break
        rows.append({'count': k, 'abs_height_error_fm': error,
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
    return {'status': status, 'target_height_fm': target, 'recommended_count': pick['count'],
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
    args = parser.parse_args()
    try:
        settings = json.loads(args.input.read_text(encoding='utf-8'), parse_float=Decimal,
                              object_pairs_hook=unique_keys)
        result = plan(settings, args.samples)
    except (ValueError, OSError, RecursionError) as err:
        parser.exit(2, f'输入或搜索失败：{err}\n')
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    else:
        render(result)


if __name__ == '__main__':
    main()
