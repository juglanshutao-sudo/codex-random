"""Offline exact filament allocation for short print queues."""
import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SHARED = ('id', 'material', 'color', 'diameter_mm')
SPOOL_FIELDS = SHARED + ('net_g', 'reserve_g')
JOB_FIELDS = SHARED + ('grams', 'priority')
MAX_SPOOLS, MAX_JOBS, MAX_STATES = 8, 20, 120_000


class PlanError(ValueError):
    pass


@dataclass(frozen=True)
class Spool:
    id: str
    material: str
    color: str
    diameter: int  # hundredths of a millimetre
    net: int       # tenths of a gram, excluding spool tare
    reserve: int

    @property
    def usable(self):
        return self.net - self.reserve


@dataclass(frozen=True)
class Job:
    id: str
    material: str
    color: str
    diameter: int
    grams: int     # tenths of a gram
    priority: int


def fixed(raw, places):
    """Parse an unsigned decimal exactly, without binary float rounding."""
    if not re.fullmatch(r'[0-9]{1,7}(?:\.[0-9]{1,' + str(places) + r'})?', raw):
        raise PlanError(f'数值 {raw!r} 应为非负十进制数，最多 {places} 位小数、7 位整数')
    whole, _, frac = raw.partition('.')
    return int(whole) * 10**places + int(frac.ljust(places, '0'))


def read_table(path, spool):
    fields = SPOOL_FIELDS if spool else JOB_FIELDS
    rows = []
    seen = set()
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        if tuple(next(reader, [])) != fields:
            raise PlanError(f'{path} 的表头应为 {",".join(fields)}')
        for row in reader:
            if not row:
                continue
            try:
                values = [v.strip() for v in row]
                if len(values) != len(fields) or any(not v or not v.isprintable() for v in values):
                    raise PlanError('栏位缺失、多余或含控制字符')
                key, material, color, dia, weight, last = values
                if key in seen:
                    raise PlanError(f'重复 ID {key}')
                seen.add(key)
                diameter = fixed(dia, 2)
                amount = fixed(weight, 1)
                if not diameter or material == '*' or (spool and color == '*'):
                    raise PlanError('直径须大于零，只有作业颜色允许通配符 *')
                common = (key, material.casefold(), color.casefold(), diameter)
                if spool:
                    reserve = fixed(last, 1)
                    if reserve > amount:
                        raise PlanError('保留量大于线材净重')
                    item = Spool(*common, amount, reserve)
                else:
                    if amount == 0 or last not in ('1', '2', '3'):
                        raise PlanError('作业用量须大于零，优先级须为 1、2、3')
                    item = Job(*common, amount, int(last))
                rows.append(item)
                if len(rows) > (MAX_SPOOLS if spool else MAX_JOBS):
                    raise PlanError('超出精确求解范围（最多 8 卷、20 项作业）')
            except PlanError as exc:
                raise PlanError(f'{path} 第 {reader.line_num} 行：{exc}') from exc
    return sorted(rows, key=lambda item: item.id) if spool else rows


def match(spool, job):
    return (spool.material == job.material and spool.diameter == job.diameter
            and job.color in ('*', spool.color))


def solve(spools, jobs, state_limit=MAX_STATES):
    if len(spools) > MAX_SPOOLS or len(jobs) > MAX_JOBS:
        raise PlanError('超出精确求解范围（最多 8 卷、20 项作业）')
    compatible = [[i for i, sp in enumerate(spools) if match(sp, job)] for job in jobs]
    visited = 0
    # Base len(jobs)+1 prevents the count of any lower tier reaching one
    # higher tier. The grams component cannot carry into the smallest tier.
    base = len(jobs) + 1
    weight_unit = sum(job.grams for job in jobs) + 1
    values = [base ** (3 - j.priority) * weight_unit + j.grams for j in jobs]

    @lru_cache(maxsize=None)
    def best(index, left):
        nonlocal visited
        visited += 1
        if visited > state_limit:
            raise PlanError(f'搜索超过 {state_limit} 状态，未取得完整最优排单')
        if index == len(jobs):
            return 0, None
        job = jobs[index]
        high_score, choice = -1, None
        for i in compatible[index]:
            if left[i] < job.grams:
                continue
            following = list(left)
            following[i] -= job.grams
            score = values[index] + best(index + 1, tuple(following))[0]
            if score > high_score:
                high_score, choice = score, i
        skip_score = best(index + 1, left)[0]
        return (skip_score, None) if skip_score > high_score else (high_score, choice)

    left = tuple(sp.usable for sp in spools)
    try:
        best(0, left)
        path = []
        for k, job in enumerate(jobs):
            _, i = best(k, left)
            path.append(i)
            if i is not None:
                left = tuple(value - job.grams if n == i else value for n, value in enumerate(left))
        return tuple(path), visited
    finally:
        best.cache_clear()


def grams(unit):
    return f'{unit // 10}.{unit % 10}'


def report(spools, jobs):
    path, states = solve(spools, jobs)
    left = [sp.usable for sp in spools]
    placed = []
    counts = [0, 0, 0]
    for job, idx in zip(jobs, path):
        if idx is None:
            continue
        left[idx] -= job.grams
        counts[job.priority - 1] += 1
        placed.append(dict(job=job.id, spool=spools[idx].id, priority=job.priority,
                           use_g=grams(job.grams), usable_after_job_g=grams(left[idx])))

    refused = []
    for job, idx in zip(jobs, path):
        if idx is not None:
            continue
        options = [i for i, sp in enumerate(spools) if match(sp, job)]
        row = dict(job=job.id, material=job.material, color=job.color,
                   diameter_mm=f'{job.diameter // 100}.{job.diameter % 100:02}',
                   priority=job.priority, required_g=grams(job.grams),
                   new_spool_usable_g=grams(job.grams))
        if not options:
            row.update(reason='no_compatible_spool', best_existing_spool=None, shortfall_g=None)
        else:
            closest = max(options, key=lambda i: left[i])
            possible_alone = any(spools[i].usable >= job.grams for i in options)
            row.update(reason='allocated_elsewhere' if possible_alone else 'single_spool_capacity',
                       best_existing_spool=spools[closest].id,
                       shortfall_g=grams(job.grams - left[closest]))
        refused.append(row)
    balances = [dict(spool=sp.id, net_g=grams(sp.net), reserve_g=grams(sp.reserve),
                     assigned_g=grams(sp.usable - rem), remaining_g=grams(rem + sp.reserve),
                     usable_g=grams(rem)) for sp, rem in zip(spools, left)]
    return dict(version=1, objective=dict(count_by_priority=counts,
                total_assigned_g=grams(sum(sp.usable - rem for sp, rem in zip(spools, left)))),
                searched_states=states, assignments=placed, spools=balances, unassigned=refused)


def main():
    parser = argparse.ArgumentParser(description='以整卷兼容和保留克数规划小型打印队列，JSON 写到标准输出。')
    parser.add_argument('spools', help='库存 CSV')
    parser.add_argument('jobs', help='作业 CSV')
    args = parser.parse_args()
    try:
        plan = report(read_table(args.spools, True), read_table(args.jobs, False))
    except (OSError, UnicodeError, csv.Error, PlanError) as exc:
        parser.exit(2, f'余丝排单：{exc}\n')
    print(json.dumps(plan, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
