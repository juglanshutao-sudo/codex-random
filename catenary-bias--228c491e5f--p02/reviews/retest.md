# P02 方法与实现独立复验

2026-12-01 UTC，评审人 /root/methods。按主智能体指定的 `6dd2d989e7ddae99769b609cca9d72b5e08d22b4` 版本，在 `catenary-bias--228c491e5f--p02` 复查。实测文件指纹为 `cable.py` SHA-256 `92342f6cba943efacab2c79a7a7b44d99fbf8dc92112c7b10c29164fbb133894`，`benchmark.py` 为 `d6324c80fc389e964dff8506d01d06a4f198a5ee477f38988352ccff53e2deda`，README 为 `b0f7b837bde595080dc8cec5f61e461b787573caecc6f01551fdcd7669cbada6`。

**复验通过。** 原反例的三个 D 值保留中间零值。交点出现在三点内部、左右两端、唯一样本时，扫描均返回一次 0.043。注册四份成果逐字节重建，3552 个扫描点、12 个交点及预设联合判断保持一致。

从 `benchmark.py` 核对半跨受力平衡方程、坡度与高度两个状态的四阶段更新、H(1±b) 的独立读数阈值及单位换算。四组交叉比与 V1 解析解之差在 16、64、128 步的每次加密均下降，三个网格的最大绝对差分别为 1.97653×10⁻⁹、8.52721×10⁻¹²、5.41525×10⁻¹³。独立 45 位双曲函数给两例垂度低估 0.008336111607198 m 和 2.625965206381 m，与 RK4 的差依次为 3.63×10⁻¹⁵ m 和 4.65×10⁻¹¹ m，落在记录的参考值舍入范围。复算核对了项目引用的数值，外部原始网页的来源核对属于文献评审。

README 异位测点反例也可重建。真水平力 1519.58923248 N，偏移 10 m 处的读数 9.6049512231 m，误作跨中反演时 1580.53942612 N，相对偏高 4.010965%。±0.1 m 两端给出的力区间为 [1564.63644522, 1596.78078492] N，确实漏掉真值。

## 实际命令

在指定项目目录执行以下命令。CPython 3.12.14，mpmath 1.3.0。unittest 6 项通过，diff 和 cmp 返回 0。

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -B -m unittest -v
python3 -B cable.py study --out /tmp/methods-228c491e5f/p02-r
diff -qr evidence/v1 /tmp/methods-228c491e5f/p02-r
python3 -B benchmark.py --study /tmp/methods-228c491e5f/p02-r > /tmp/methods-228c491e5f/p02-r-benchmark.json
cmp evidence/v3_benchmark.json /tmp/methods-228c491e5f/p02-r-benchmark.json
python3 -B - <<'PY'
import cable, json
import mpmath as mp
from pathlib import Path
e=.00010559151962712399
rows=[cable.study_case(100,12,k/1000,e) for k in (42,43,44)]
for seq in (rows,rows[:2],rows[1:],rows[1:2]):
    roots=cable.crossings_for(seq,100,12,e)
    assert len(roots)==1 and roots[0]['root']==.043
mp.mp.dps=45
m=mp.mpf
def h(s):
    return 12*mp.findroot(lambda a: a*(mp.cosh(50/a)-1)-s,100)
true=h(10)
a=true/12
y=a*(mp.cosh(50/a)-mp.cosh(10/a))
print(true,y,h(y),h(y)/true-1,h(y+m('.1')),h(y-m('.1')))
assert h(y+m('.1'))>true
data=json.loads(Path('evidence/v3_benchmark.json').read_text())
for row in data['published_cases']:
    C=m(row['C_m'])
    L=m(row['span_m'])
    expected=C*(mp.cosh(L/(2*C))-1)-L**2/(8*C)
    assert abs(expected-row['published_deficit_m'])<row['rounding_m']
for row in data['crossovers']:
    errors=[abs(row['analytic']-row['rk4_'+str(n)]) for n in [16,64,128]]
    assert errors[2]<errors[1]<errors[0]
PY
```
