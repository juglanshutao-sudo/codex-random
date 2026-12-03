# 量块测量排程 · 独立复现评审 V1

检查版本 `20a75a79ecaf9e17b2ddfac7c7a0bdd34035f4d7`。2026-12-03 在 x86_64、Python 3.12.14 标准库环境中执行。按 Git 树对象校验文件内容后，使用临时副本运行。以下命令的起始目录为本项目目录。

## 判定

三组例子和登记的单项式扫描均可重现。在所有登记块阶上，均匀取样的 Thue–Morse 排程抵消 m−1 阶及以下漂移，第一项未消去的矩也与独立闭式相同。只偏移最后一个 B 的时刻即可破坏线性抵消。

## 从终端复现

```sh
python3 -B -m unittest -q
python3 -B experiments/sweep.py > /tmp/weigh-review.csv
cmp /tmp/weigh-review.csv evidence/v1/sweep.csv
for f in eight late timestamps; do
  python3 -B weigh.py "examples/$f.json" > "/tmp/weigh-$f.json"
  cmp "/tmp/weigh-$f.json" "evidence/v1/$f.json" || exit 1
done
```

5 个测试通过，150 行扫描数据和 3 份完整 JSON 输出逐字节一致。三组样例的 observed_bias 依次为 0、−3/16、1/6。

## 独立复算与反例

以旧排程拼接其补串，独立生成 A/B 次序。利用符号生成函数 ∏(1−x^(2^i)) 在 x=1 的 m 重零点，格距 h 下首个未消去的**组均值差**为 (−1)^m m!·2^(m(m−1)/2)·h^m / 2^(m−1)。将非零时间原点 −11/3、间距 5/7 送入实测时刻入口，单项式逐次核对读数偏差与闭式。在纯线性漂移中另外检查负斜率配以三组偏时，其中 37/38 靠近延迟上界。偏时例的配置使用默认单位间距。

```text
affine monomial and signed delay checks 40
ptm ABBABAAB 3 0
abba ABBAABBA 2 2
ab ABABABAB 1 -7
single late B bias -1/8 first nonzero 1
```

中间三行依次列出排程、首个非零矩次数、单位二次漂移的偏差。末行将第八个 B 从时刻 7 移到 15/2，其他时刻保持 0 到 6，漂移为 t。B 均值提高 1/8，独立核对恢复了符号和归一化。任意非均匀时刻沿用理想抵消阶数的推论被这个例子否定。已核对范围内未见实现错误。

## 可重跑的独立检查

在项目目录执行以下命令。

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from math import factorial
from weigh import analyze
tests=0
for m in range(2,7):
    order='A'
    for _ in range(m):order+=''.join('B' if x=='A' else 'A' for x in order)
    s=2**(m-1); h=F(5,7); t0=F(-11,3)
    times=[t0+h*i for i in range(2**m)]
    for k in range(m+1):
        cfg=dict(m=m,times=list(map(str,times)),coefficients=[0]*k+[1],A='-9/7',B='11/3')
        out=analyze(cfg)
        expected=F(0) if k<m else (-1)**m*factorial(m)*2**(m*(m-1)//2)*h**m/s
        assert out['order']==order
        assert out['observed_bias']==out['predicted_bias']==expected
        assert out['first_nonzero']==m
        tests+=1
    for delay in [F(0),F(1,103),F(37,38)]:
        out=analyze(dict(m=m,a_delay=str(delay),coefficients=['100/7','-11/13']))
        assert out['observed_bias']==F(-11,13)*delay
        tests+=1
print('affine monomial and signed delay checks',tests)
for scheme in ['ptm','abba','ab']:
    out=analyze(dict(m=3,scheme=scheme,coefficients=[0,0,1]))
    print(scheme,out['order'],out['first_nonzero'],out['observed_bias'])
ts=[0,1,2,3,4,5,6,'15/2']
out=analyze(dict(m=3,times=ts,coefficients=[0,1]))
print('single late B bias',out['observed_bias'],'first nonzero',out['first_nonzero'])
PY
```
