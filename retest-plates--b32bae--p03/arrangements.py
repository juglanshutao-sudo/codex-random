"""Observed ordered industrial batches and their exact fixed-count permutation baseline."""
import csv
import re
from collections import Counter, defaultdict
from math import comb, lcm


def checked_mask(raw, n):
    if not isinstance(raw, str) or not re.fullmatch(rf"[0-9a-fA-F]{{{(n+3)//4}}}", raw):
        raise ValueError(f"defect_mask_hex 需要 {(n+3)//4} 位十六进制，保留前导零")
    if int(raw, 16).bit_length() > n:
        raise ValueError("掩码高位超过批量")
    return raw.lower()


def read_batches(path, n):
    grouped = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp, strict=True)
        headers = reader.fieldnames or []
        fields = set(headers).intersection({"defect_mask_hex", "defect_bits"})
        if len(fields) != 1 or len(set(headers)) != len(headers):
            raise ValueError("CSV 需要 defect_mask_hex 或 defect_bits 其中一列，列名不能重复")
        field = fields.pop()
        for row in reader:
            try:
                if None in row or None in row.values():
                    raise ValueError("行列数与表头不符")
                series = row.get("series", "sample").strip()
                if not series:
                    raise ValueError("series 需要填写系列名")
                raw = row[field].strip()
                if field == "defect_bits":
                    if not re.fullmatch(rf"[01]{{{n}}}", raw):
                        raise ValueError(f"defect_bits 应有 {n} 位 0 或 1")
                    raw = format(int(raw, 2), f"0{(n+3)//4}x")
                grouped[series].append(checked_mask(raw, n))
            except ValueError as err:
                raise ValueError(f"CSV 第 {reader.line_num} 行：{err}") from err
    if not grouped:
        raise ValueError("CSV 需要至少一个批次")
    return dict(grouped)


def restore_batches(value, n):
    if not isinstance(value, dict) or not value:
        raise ValueError("报告中缺少批次系列")
    grouped = {}
    for name, values in value.items():
        if not isinstance(name, str) or not name.strip() or not isinstance(values, list) or not values:
            raise ValueError("报告中的批次系列名称或掩码列表无效")
        grouped[name] = [checked_mask(raw, n) for raw in values]
    return grouped


def observed_load(bits, k):
    if k == 1:
        return 0
    load = 0
    for start in range(0, len(bits), k):
        group = bits[start:start+k]
        if len(group) > 1 and "1" in group:
            load += len(group)
    return load


def permutation_mass(n, k, defects):
    """Count masks by occupied full groups; handle an occupied remainder separately."""
    total = comb(n, defects)
    if k == 1 or defects == 0:
        return {0: total}
    full, remainder = divmod(n, k)
    # A[j] counts ways for j specified full groups to all be occupied.
    # With optional remainder allowed, B[j] includes both states of that group.
    a, b = [], []
    mass = Counter()
    for j in range(min(full, defects) + 1):
        only_full = comb(k*j, defects)
        with_remainder = comb(k*j + remainder, defects)
        for i in range(j):
            subsets = comb(j, i)
            only_full -= subsets * a[i]
            with_remainder -= subsets * b[i]
        a.append(only_full)
        b.append(with_remainder)
        choices = comb(full, j)
        mass[k*j] += choices * only_full
        tail_load = remainder if remainder > 1 else 0
        mass[k*j+tail_load] += choices * (with_remainder - only_full)
    return {load: weight for load, weight in mass.items() if weight}


def replay_distributions(n, k, bits, defect_counts):
    observed = Counter(observed_load(row, k) for row in bits)
    # Each input batch has equal weight even if its number of permutations differs.
    shuffles = {d: comb(n, d) for d in defect_counts}
    common = lcm(*shuffles.values())
    shuffled = Counter()
    for d, batch_count in defect_counts.items():
        factor = batch_count * (common // shuffles[d])
        for load, count in permutation_mass(n, k, d).items():
            shuffled[load] += factor * count
    return (observed, len(bits)), (shuffled, common * len(bits))
