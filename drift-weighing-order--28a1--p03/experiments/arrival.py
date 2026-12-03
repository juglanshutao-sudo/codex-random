"""复验每次 A 偏时、仅 B→A 偏时、等距首失效阶的三个独立公式。"""
import csv
from fractions import Fraction as F
from math import factorial
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from weigh import analyze

out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["m","model","degree","delay","analytic_bias","replay_bias","first_nonzero"])
for m in range(2,7):
    size = 2**m
    # 补串递推独立生成顺序，再把预期顺序与主程序比较。
    order = "A"
    for _ in range(m):
        order += order.translate(str.maketrans("AB","BA"))
    count = order.count("BA")
    delta = F(1,4)
    transition = [F(i) + (delta if i>0 and order[i-1:i+1]=="BA" else 0) for i in range(size)]
    exact = F((-1)**m * factorial(m) * 2**(m*(m-1)//2), size//2)
    cases = [("ideal",m,0,{},exact),
             ("each_A",1,delta,{"a_delay":str(delta)},delta),
             ("B_to_A",1,delta,{"times":list(map(str,transition))},delta*count/(size//2))]
    if m >= 3:
        cases.append(("each_A",2,delta,{"a_delay":str(delta)},delta*(size-1)+delta**2))
    for label, k, d, config, expected in cases:
        report = analyze({"m":m,"coefficients":[0]*k+[1],**config})
        assert report["order"] == order
        assert report["observed_bias"] == report["predicted_bias"] == expected
        out.writerow([m,label,k,d,expected,report["observed_bias"],report["first_nonzero"]])
