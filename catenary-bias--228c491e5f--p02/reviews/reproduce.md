# P02 复现与反例评审

评审人：独立复现实验员 B，2026-12-01。对象为 V1 冻结提交 `75eb7217f83e69b0000564e9fb673804d0bdc9c3` 下的 `catenary-bias--228c491e5f--p02/`。环境为 Linux、CPython 3.12.14。

**裁决。** 三个跨度下的登记判据均得到支持。误差带针对已知测点在跨中的情形，横向定位偏差可使张力区间漏掉真值。

## 实际重跑与独立核算

```sh
cd /workspace/review-b/catenary-bias--228c491e5f--p02
export PYTHONDONTWRITEBYTECODE=1
python3 cable.py study --out /tmp/repro-b-75eb7217-p02
diff -rq evidence/v1 /tmp/repro-b-75eb7217-p02
python3 -m unittest -q
python3 cable.py infer --span 100 --weight 12 --sag 10 --error .1 > /tmp/repro-b-75eb7217-p02-example.json
cmp evidence/reading.json /tmp/repro-b-75eb7217-p02-example.json
python3 cable.py infer --span 100 --weight 12 --sag 1 --error 1
```

四份正式文件及单点样例逐字节相同，四项单元测试通过。3,552 条原始扫描记录中，我用抛物线张力与真张力的绝对差，减去两端点相对真值的最坏绝对差，再除以真张力。与 `difference` 的最大差为 5.56×10⁻¹⁷。零端点试验正确输出 `unbounded_above` 和 null 上界。

另用标准库 Decimal 的 45 位有效数字实现 `r=(exp(x)+exp(−x)−2)/(4x)`，在 [0,4r] 二分 105 次反求 x，直接用 1/x 比较归一化张力。δ/L=0.001 时四个预设点的 D 依次为 −0.04076731、−0.02341235、+0.00304412、+0.03378430。在 [0.005,0.300] 二分 D 44 次，四种分辨率的交叉 r 独立得到 0.04222519570、0.07238243211、0.09139962927、0.11556987786。固定 r=0.10，将 δ/L 加倍至 0.002，D 变为 −0.00700624。

## 新的测点定位反例

同一根等高、自重柔索的真实跨中垂度为 10 m。若测点偏离跨中 10 m，几何上得到的读数会变小。令 a=H/w，实测位置相对跨中为 d，则该处到支点水平线的垂直距离是 a[cosh(L/(2a))−cosh(d/a)]。以下代码用该式生成读数，沿默认的跨中入口反演。

```sh
python3 -B - <<'PY'
from math import cosh
from cable import infer
H = infer(100,12,10,0)['exact_H_N']
a = H / 12
reading = a*(cosh(50/a) - cosh(10/a))
r = infer(100,12,reading,.1)
print(H,reading,r['exact_H_N'],r['H_at_high_sag_N'],r['H_at_low_sag_N'])
PY
```

真张力为 1519.5892 N，读数为 9.6049512 m。误解读数位置得到 1580.5394 N，偏高 4.0110%；±0.1 m 对应的 1564.6364–1596.7808 N 区间排除了真值。建议在正式扫描旁增列横向定位误差或给出固定垂度、固定分辨率下的允许测点偏移量。数值来自同一理想索的几何计算，未检验安装现场和真实测量误差分布。
