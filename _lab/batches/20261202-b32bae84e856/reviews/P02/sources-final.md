# P02 最终独立评审 · 半开窗判决与测速假设

**通过。** V3 可解析的同高端点反例已修复。V4 对包含端点、排除端点与窗内驻峰的处理符合独立计算。仍允许一般内部峰在证据不足时保留未决，此边界已明确告知读者。

独立评审 A，未参加实现。固定提交 `4c3a701b05e6c34086091728d19a6c74a6da3fa6`，子树 `adfb872157c7ab1ac1adf82397baba25faf9465e`。用 `git rev-parse 4c3a701b05e6c34086091728d19a6c74a6da3fa6:residue-tach--b32bae--p02` 核实子树，以 `git archive adfb872157c7ab1ac1adf82397baba25faf9465e` 提取独立工作副本。以下命令从项目根目录运行。

## 旧反例与新增独立样例

原时间 [0,4,8]、角度 [0,1/4,0] 的剖面模平方为 1+4cos²(8πv)。在 [0.05,0.075) 上，只有包含的 0.05 取得最优值。V4 返回 `unique_peak [0.05]`，提供速度 1/20 与 3/40 的精确等高证明，并把排除上界与可取最优值同高标记为真。相邻双侧分数的改变会改变判决。此前窄窗谷底左侧返回正常下界，κ=10¹² 的近同分案例仍返回负速度 −0.12245384852314689 与似然差 1.2454902737036657，精确反射对照保留两个速度解。

我另外从公式构造了 108 个新案例。对原始三读数加任意共同相位 φ 和匀速漂移 s，剖面模平方变为 1+4cos²(8π(v−s))。绕其谷底取对称窗时，唯一可取解是下界；将排除上界向左微移仍取下界，向右微移则只有上界极限较高。此次用了两个初相、三个漂移、三个谷底、两种窗宽和三种扰动，时间起点另设 317，集中度固定 10⁸。108 项判决与闭式结果全部相符，72 项为唯一下界、36 项为不可达上界。

```sh
python -B - <<'PY'
from fractions import Fraction as F
from collections import Counter
from tach import fit
counts=Counter()
for ph in (F(0),F(5,16)):
 for speed in (F(-3,8),F(0),F(5,16)):
  for valley in (F(-1,16),F(1,16),F(3,16)):
   for width in (F(1,100),F(1,32)):
    angles=[float((ph+speed*t+offset)%1) for t,offset in [(0,0),(4,F(1,4)),(8,0)]]
    lo=speed+valley-width
    for noise in (F(-1,10**12),F(0),F(1,10**12)):
     hi=speed+valley+width+noise
     case=dict(times=[317,321,325],angles=angles,window=[float(lo),float(hi)],kappa=10**8)
     out=fit(case); expected='unique_peak' if noise<=0 else 'unattained_upper_limit'
     assert out['status']==expected,(case,out['status'],expected)
     assert out['best_speeds']==([float(lo)] if noise<=0 else [])
     counts[expected]+=1
print(dict(counts))
for lo,hi in [(.0625,.125),(.0625,.12500001),(-.125,-.0625),(-.505,-.4375)]:
 t=[0,1,8] if lo==-.505 else [0,4,8]
 r=fit(dict(times=t,angles=[0,0,0],window=[lo,hi],kappa=12))
 print((lo,hi),r['status'],r['best_speeds'],r['upper_limit_shares_attained_optimum'])
PY
```

末四行分别为 `unique_peak [0.0625] True`、`tied_peaks [0.0625,0.125] None`、`unique_peak [-0.125] True`、`unique_peak [-0.5] True`。第一项的上界恰为驻峰，第二项使该驻峰进入窗内；第四项则有窗内驻峰与排除上界等高。这里的 True 仅说明作为极限的上界与一个可取解等高。

## 证书、文献与结论范围

核读 `precision.exact_scores`、`known_speed`、`tach.fit` 与端点参照脚本。有限小数读数及速度分母只含 2、5，在可证明的峰区中心除以 8 也保留该性质。每一项余弦可写为一对正负指数单位根，将不同速度统一到相同阶数，按互素素数幂分解后化为幂基。φ(2ᵃ5ᵇ)=φ(2ᵃ)φ(5ᵇ)，因此被合并的相同整数坐标是等高的代数证明。该实现的符号范围包括给定有理窗界及部分已证明坐标的驻峰。其他内部峰仍依赖既有别名、反射关系或高精度排序。README 对输入按浮点读取然后以最短十进制回读、一般代数驻点未符号求解及未决状态均有说明。

```sh
python -B -m unittest -q
python -B endpoint_oracle.py > rebuilt-oracle.json
cmp rebuilt-oracle.json evidence/v4-endpoint-comparison.json
python -B quadratics.py examples/hidden-acceleration.json --extra-tick 4 | cmp - evidence/quadratic-branches.json
python -B experiment.py --out independent_output
cmp evidence/trials.csv.gz independent_output/trials.csv.gz
cmp evidence/rates.csv independent_output/rates.csv
cmp evidence/contrast.json independent_output/contrast.json
cmp evidence/rates.png independent_output/rates.png
```

14 项测试通过，21 个归档端点案例的参照输出、八条有理二次轨迹、5,760 行仿真、汇总数字与图均重现。主比较仍为 320 对仿真中的强制错圈率差 44.0625 个百分点，配对区间 [37.1875,50.625] 个百分点。三读数符合匀速也可符合不同加速轨迹；第四次读取能区分样例中八条精确二次轨迹，其效果仍受角噪与所选动力学族限制，没有采集真实第四次读数。

Eyer 与 Bartholdi 的谱窗直观与采样时刻差的最大公约数已有先例；Li 等处理的是带误差余数重建，不能从该文移植本实验的置信界限。本项目的应用贡献是三次编码器绝对角读数的完整分支判决、半开窗诊断和可复算的动力学反例。SciPy 的圆周密度支持余弦对数似然，三次测量共享初相。V4 没有把改动表述成新的普适采样理论，模拟指标也未被当作实际编码器性能。[Eyer 与 Bartholdi](https://aas.aanda.org/articles/aas/pdf/1999/04/ds1574.pdf) · [Li 等原论文](https://www.eecis.udel.edu/~xxia/LiLiangXia.pdf) · [SciPy 密度定义](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.vonmises.html)
