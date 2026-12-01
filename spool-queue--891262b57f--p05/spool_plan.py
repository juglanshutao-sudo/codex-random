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


def slicer_grams(raw):
    micrograms = fixed(raw, 6)
    return (micrograms + 99_999) // 100_000


def read_table(path, spool, intake=None):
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
                if not spool and intake is not None:
                    amount = slicer_grams(weight)
                    intake.append(dict(job=key, estimate_g=weight, planned_g=grams(amount)))
                else:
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


def solve(spools, jobs, state_limit=MAX_STATES, *, required=None, reference=None):
    if len(spools) > MAX_SPOOLS or len(jobs) > MAX_JOBS:
        raise PlanError('超出精确求解范围（最多 8 卷、20 项作业）')
    compatible = [[i for i, sp in enumerate(spools) if match(sp, job)] for job in jobs]
    visited = 0
    # Base len(jobs)+1 prevents the count of any lower tier reaching one
    # higher tier. The grams component cannot carry into the smallest tier.
    base = len(jobs) + 1
    weight_unit = sum(job.grams for job in jobs) + 1
    values = [base ** (3 - j.priority) * weight_unit + j.grams for j in jobs]

    # For a replan only, a single primary score point dominates all row edits.
    if reference is not None:
        values = [value * base for value in values]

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
            suffix, _ = best(index + 1, tuple(following))
            if suffix < 0:
                continue
            unchanged = reference is not None and reference[index] == i
            score = values[index] + suffix + int(unchanged)
            if score > high_score:
                high_score, choice = score, i
        if index == required:
            return high_score, choice
        skip_score = best(index + 1, left)[0]
        if skip_score >= 0 and reference is not None and reference[index] is None:
            skip_score += 1
        return (skip_score, None) if skip_score > high_score else (high_score, choice)

    left = tuple(sp.usable for sp in spools)
    try:
        if best(0, left)[0] < 0:
            raise PlanError('强制作业不能分配给任何一卷')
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
    sign = '-' if unit < 0 else ''
    return f'{sign}{abs(unit) // 10}.{abs(unit) % 10}'


def report(spools, jobs):
    return describe(spools, jobs, *solve(spools, jobs))


def describe(spools, jobs, path, states):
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


def compare_forced(spools, jobs, job_id):
    target = next((idx for idx, job in enumerate(jobs) if job.id == job_id), None)
    if target is None:
        raise PlanError(f'强制单 ID {job_id!r} 不在队列中')
    original, states = solve(spools, jobs)
    baseline = describe(spools, jobs, original, states)
    result = dict(forced_job=job_id, baseline=baseline)
    wanted = jobs[target]
    if not any(match(sp, wanted) and sp.usable >= wanted.grams for sp in spools):
        stock = []
        for sp in spools:
            mismatches = []
            if sp.material != wanted.material:
                mismatches.append('material')
            if wanted.color not in ('*', sp.color):
                mismatches.append('color')
            if sp.diameter != wanted.diameter:
                mismatches.append('diameter_mm')
            stock.append(dict(spool=sp.id, mismatches=mismatches, initial_usable_g=grams(sp.usable),
                              minimum_extra_usable_g=None if mismatches else grams(wanted.grams - sp.usable)))
        result.update(status='infeasible', alternative=None,
                      witness=dict(required_g=grams(wanted.grams), spools=stock))
        return result
    if original[target] is not None:
        revised = original
        alternative = baseline
    else:
        revised, states = solve(spools, jobs, required=target, reference=original)
        alternative = describe(spools, jobs, revised, states)
    admitted, displaced, reassigned = [], [], []
    count_delta = [0, 0, 0]
    mass_delta = 0
    for job, before, after in zip(jobs, original, revised):
        if before == after:
            continue
        if before is None:
            admitted.append(job.id)
            count_delta[job.priority - 1] += 1
            mass_delta += job.grams
        elif after is None:
            displaced.append(job.id)
            count_delta[job.priority - 1] -= 1
            mass_delta -= job.grams
        else:
            reassigned.append(dict(job=job.id, old_spool=spools[before].id, new_spool=spools[after].id))
    result.update(status='feasible', alternative=alternative, admitted=admitted, displaced=displaced,
                  reassigned=reassigned, delta=dict(count_by_priority=count_delta,
                  total_assigned_g=grams(mass_delta)))
    return result


def main():
    parser = argparse.ArgumentParser(description='以整卷兼容和保留克数规划小型打印队列，JSON 写到标准输出。')
    parser.add_argument('spools', help='库存 CSV')
    parser.add_argument('jobs', help='作业 CSV')
    parser.add_argument('--slicer-precision', action='store_true', help='将切片克数向上取到 0.1 g，输出原始和计划值')
    parser.add_argument('--force', metavar='JOB_ID', help='比较原排单与指定作业必须接单的精确方案')
    args = parser.parse_args()
    try:
        intake = [] if args.slicer_precision else None
        spools = read_table(args.spools, True)
        jobs = read_table(args.jobs, False, intake)
        plan = report(spools, jobs) if args.force is None else compare_forced(spools, jobs, args.force)
        if intake is not None:
            plan['slicer_intake'] = intake
    except (OSError, UnicodeError, csv.Error, PlanError) as exc:
        parser.exit(2, f'余丝排单：{exc}\n')
    print(json.dumps(plan, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
