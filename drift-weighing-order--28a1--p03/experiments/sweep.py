"""单项式回放矩阵。CSV 每行是一组独立配置及其实际结果。"""
import csv
from fractions import Fraction as F
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weigh import analyze

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow("m scheme delay k mean_difference expected_bias observed_bias matches".split())
for m in range(2, 7):
    for scheme in ["ab", "abba", "ptm"]:
        for delay in ["0", "1/4"]:
            for k in range(m+1):
                case = {"m": m, "scheme": scheme, "a_delay": delay, "coefficients": [0]*k+[1],
                        "A": "13/5", "B": "-2/3"}
                result = analyze(case)
                moment = result["moments"][k]["mean_difference"]
                # 各候选均有两个独立算路：逐个单项式用相同输入读数与矩证书比较。
                check = result["certificate_matches"]
                if scheme == "ptm":
                    if delay == "0":
                        check &= moment == 0 if k < m else moment != 0
                    elif k == 1:
                        check &= moment == F(delay)
                writer.writerow([m, scheme, delay, k, moment, result["predicted_bias"],
                                 result["observed_bias"], check])
                if not check:
                    raise SystemExit(1)
