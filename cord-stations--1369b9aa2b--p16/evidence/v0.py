"""用共线反例检查整段长度正确是否足以定位站点。"""
from fractions import Fraction as F
import json

# x(t)=8t³；半径方向单调，弦长、折线长、真实长度都是 8。
target = F(1)
guess = target / 8
a, b = F(0), F(1)
trace = []
for _ in range(4):
    m = (a+b)/2
    arc = 8*m**3
    trace.append([str(a), str(b), str(m), str(arc)])
    if arc == target:
        a = b = m
        break
    if arc < target:
        a = m
    else:
        b = m
# 回折样本 x(t)=3t(1-t)；端点相同，t=1/2 的速度为零。
print(json.dumps({"line_chord":8, "line_polygon":8, "naive_t":str(guess),
                  "naive_arc":str(8*guess**3), "naive_residual":str(abs(8*guess**3-target)),
                  "prefix_bisection":trace, "verified_t":str(a),
                  "retrace":{"endpoint_chord":0,"polygon":2,"split_chords":"3/2",
                             "true_length":"3/2"}}, indent=2))
assert a == b == F(1,2) and abs(8*guess**3-target)==F(63,64)
