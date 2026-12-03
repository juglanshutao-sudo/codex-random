"""逐尾聚合 FSAdata SpotVA2，按左闭右开的一英寸全长档制表。"""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
from pathlib import Path
import argparse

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
    out.mkdir(parents=True, exist_ok=False)
    with (out / "lengths.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["stratum", "length_bin", "total"])
        for band, size in sorted(totals.items()):
            writer.writerow([LAYER, f"[{band},{band+1}) in", size])
    with (out / "ages.csv").open("w", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["stratum", "length_bin", "age", "read_count"])
        for (band, age), n in sorted(ages.items()):
            writer.writerow([LAYER, f"[{band},{band+1}) in", age, n])
    print(f"原始 {sum(totals.values())} 尾，读龄 {sum(ages.values())} 尾，{len(totals)} 个一英寸档")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="新建的输入目录")
    prepare(parser.parse_args().output)
