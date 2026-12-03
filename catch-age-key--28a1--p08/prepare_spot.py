"""逐尾聚合 FSAdata SpotVA2，按左闭右开的一英寸全长档制表。"""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
from pathlib import Path
import argparse

from catch_age import publish

ROOT = Path(__file__).parent
SOURCE = ROOT / "raw" / "SpotVA2.csv"
SHA256 = "5ab43d709ae01d22a51b3084a19ae65fdcbbdc11c66ad74e207888fe440fb0ea"
LAYER = "VMRC-2002-Spot"


def prepare(out):
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SHA256:
        raise ValueError("SpotVA2 原始文件校验失败")
    totals = Counter()
    ages = Counter()
    with SOURCE.open(newline="") as handle:
        for row in csv.DictReader(handle):
            band = int(Decimal(row["tl"]))
            totals[band] += 1
            if row["age"] != "NA":
                ages[band, int(row["age"])] += 1
    length_rows = [(LAYER, f"[{band},{band+1}) in", size)
                   for band, size in sorted(totals.items())]
    age_rows = [(LAYER, f"[{band},{band+1}) in", age, n)
                for (band, age), n in sorted(ages.items())]
    publish({"lengths.csv": (["stratum", "length_bin", "total"], length_rows),
             "ages.csv": (["stratum", "length_bin", "age", "read_count"], age_rows)}, out)
    print(f"原始 {sum(totals.values())} 尾，读龄 {sum(ages.values())} 尾，{len(totals)} 个一英寸档")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="新建的输入目录")
    try:
        prepare(parser.parse_args().output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"准备失败：{error}。请指定可写父目录下的新目录名。\n")
