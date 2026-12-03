"""对同一批 Spot 教学资料的子样本估计和完整读龄计数做外部对照。"""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory

from catch_age import estimate, load_inputs, number, publish
from prepare_spot import SOURCE as MASKED, prepare

FULL = Path(__file__).parent / "raw" / "fsa" / "SpotVA1.csv"
FULL_SHA = "0eef4a17f60966cc11be7c8e42428732dca2e5d5e8da7f94d86a1986f377a100"


def observed(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return [(Decimal(row["tl"]), None if row["age"] == "NA" else int(row["age"]))
                for row in csv.DictReader(handle)]


def comparable(full, masked):
    if any(age is None for _, age in full):
        raise ValueError("对照文件含缺失年龄，无法作为完整读龄计数")
    if Counter(length for length, _ in full) != Counter(length for length, _ in masked):
        raise ValueError("两份文件的逐尾体长多重集合不相符")
    retained = Counter((length, age) for length, age in masked if age is not None)
    if retained - Counter(full):
        raise ValueError("保留读龄的长度—年龄组合及其重复数与完整文件不相容")


def report(out):
    # 产生估计时仅读取 SpotVA2。随后才引入外部对照。
    with TemporaryDirectory() as tmp:
        inputs = Path(tmp) / "input"
        prepare(inputs)
        results = estimate(*load_inputs(inputs/"lengths.csv", inputs/"ages.csv"))
    columns, rows = results["ages.csv"]
    estimates = {int(row[1]): Fraction(row[columns.index("expected_exact")]) for row in rows}
    _, balances = results["balance.csv"]
    _, size, n_read, covered, _, _ = balances[0]
    if hashlib.sha256(FULL.read_bytes()).hexdigest() != FULL_SHA:
        raise ValueError("SpotVA1 原始文件的 SHA-256 不匹配")
    full, masked = observed(FULL), observed(MASKED)
    comparable(full, masked)
    counts = Counter(age for _, age in full)
    sample = Counter(age for _, age in masked if age is not None)
    if len(full) != size or sum(sample.values()) != n_read:
        raise ValueError("原始观察与估计输入的总体或读龄总数不符")
    differences = []
    omissions = []
    abs_error = Fraction()
    for age in sorted(counts.keys() | estimates.keys()):
        in_key = age in estimates
        est = estimates.get(age, Fraction())
        delta = est - counts[age]
        abs_error += abs(delta)
        differences.append((age, counts[age], sample[age], int(in_key), number(est) if in_key else "",
                            number(delta), number(100*delta/size)))
        if not in_key and counts[age]:
            lengths = Counter(length for length, recorded_age in full if recorded_age == age)
            for length, count in sorted(lengths.items()):
                band = int(length)
                omissions.append((age, str(length), f"[{band},{band+1}) in", count))
    tv = abs_error / (2*size)
    publish({
        "age_errors.csv": (["age","reference_count","retained_count","in_estimated_ages",
                            "estimated_count","estimated_minus_reference","share_error_pp"], differences),
        "missed_age_lengths.csv": (["age","teaching_length_in","length_bin","reference_count"], omissions),
        "summary.csv": (["total","retained","length_covered","reference_age_classes",
                         "retained_age_classes","abs_error_sum","total_variation","total_variation_exact"],
                        [(size,n_read,covered,len(counts),len(sample),number(abs_error),number(tv),str(tv))]),
    }, out)
    print(f"对照 {size} 尾：体长多重集合一致，{n_read} 个保留读龄的长度与年龄计数均相容。")
    print(f"覆盖体长档内有 {covered} 尾；完整 {len(counts)} 个年龄类，保留 {len(sample)} 个。")
    print(f"各龄期望与对照之差的绝对值之和为 {number(abs_error)} 尾，组成总变差距离为 {number(tv)}。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="新建的审计输出目录")
    try:
        report(parser.parse_args().output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"审计失败：{error}\n")
