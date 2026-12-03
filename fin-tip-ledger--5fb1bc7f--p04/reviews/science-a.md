# 独立科学评审 A · Fin Tip Ledger

## V1 · 2026-12-03

评审人 science_a。版本 `1d403524b3a39d08f9bc89ac358f96e40bbb992e`。通过预注册三个条件判断及该一维模型的解释。后续可补全参数网格之间如何选择近似这一研究问题。

**原始资料。** 华盛顿大学所列教材摘页表 3.5 给圆针的 L+D/4，等同于本项目的 L+A/P。Lienhard 教材第 4 章用横向尺度 A/P 构造 Bi 并说明低横向热阻假设。当前六版站和章节目录可查，第一次打开项目使用的 MIT 附件直链失败，核对章节公式时补查了作者公开旧版。Sparrow 与 Hsu 的原研究为绝热护罩、有间隙、层流翅片阵列，求的是耦合流场中的系数。他们比较的尖端与邻侧局部平均的最大差约 25%，抑制端部对流后邻侧系数还会上升。这里的 0、0.25、1、4 是给定系数的灵敏度扫描。V1 文本已经说明没有测定实际系数。跨其他 1,828 份本地登记检索“翅片尖端”“对流尖端”“fin-tip”“corrected fin length”无命中。[Incropera 系列表 3.5，页 169](https://courses.washington.edu/mengr503/Fins_Incropera.pdf#page=16) · [Lienhard 作者站](https://ahtt.mit.edu/) · [作者公开版第 4 章](https://ahtt.mit.edu/wp-content/uploads/2020/08/AHTTv510.pdf#page=175) · [Sparrow 与 Hsu，1981](https://experts.umn.edu/en/publications/analytically-determined-fin-tip-heat-transfer-coefficients/)

**实际检查。** 将 `git archive 1d403524b3a39d08f9bc89ac358f96e40bbb992e:fin-tip-ledger--5fb1bc7f--p04` 解至空目录。在其中用 Python 3.12.14 运行 `python ledger.py solve examples/pin.json --out ../a-solve` 与 `python ledger.py sweep --out ../a-sweep`，检查 `fin_model.Exact`、`compute` 与原始 `models.csv`，打开结果热图。样例 q_Robin=0.945246683 W、q_FV=0.94521533 W。60 个物理点、240 个有限体积求解，修正长度法有 30 个点超过 1%。与尖端系数相同的三档侧 Bi 中，最大绝对偏差分别为 0.004395%、0.105226%、0.799389%。热图的 C09 +102.64% 和 C12 −56.90% 与数据一致。

```sh
python - <<'PY'
import csv,math
rows=list(csv.DictReader(open('evidence/sweep/models.csv')))
for b in (.001,.01,.05):
    e=[abs(float(r['err_corrected'])) for r in rows
       if float(r['Bi_side'])==b and float(r['tip_to_side_h'])==1]
    print(b,max(e),math.tanh(math.sqrt(b))/math.sqrt(b))
short=[r for r in rows if float(r['length_m'])/.004<1]
print(len(short),sum(abs(float(r['err_corrected']))>.01 for r in short))
PY
```

从 models.csv 分组重判，hₜ/h=1 的 15/15 个条件满足修正长度误差更小，hₜ=0 的 15/15 个条件满足真实长度绝热误差为零且修正长度正偏。按 grids.csv 中 condition 分组并按 cells 排序，180/180 个相邻网格加密的有限体积绝对误差下降。

**范围。** 60 组中 12 组 L/D<1，其中 9 组超过修正长度法的 1% 门槛。两个极值的 L/D 同为 0.223607。C12 用相同特征长度计算的尖端 Bi 为 0.2，侧面为 0.05。L/D 只作描述；这些条件没有横向温差真值，不能据这次计算给实际翅片一个额外误差百分数。原项目清楚标出给定系数、定常一维、无辐射及真实装置未校验的限制。

**下版可验收的问题。** 强弱两种近似的选择在 hₜ/h=0.25 与 1 之间有整段空档。方程给出可交叉检验的连续边界。定义 s=√Bi、t=tanh(mL)、ρ=hₜ/h。Robin 的无量纲热流为 (t+ρs)/(1+ρst)，修正长度为 tanh(mL+s)。二者相等时 ρ=tanh(s)/s，与 mL 无关；三档 Bi 的根分别为 0.999666800、0.996679946、0.983660055，左右两侧过估和低估互换。若开发参数间的选法，还须与“两种近似绝对误差相等”这一不同问题分别命名并求解。后者的独立验收可令 Robin 热流等于绝热和修正热流的中点；原 15 组 (mL,Bi) 算出的临界 ρ 总范围为 0.44313–0.49828。可在根两侧各运行一个真实几何、自定义系数的输入验证比较方向，另列边界外未覆盖的物理条件。

## V3 最终复验 · 2026-12-03

**判定通过。** 最终指纹 `49f707c9e3828c4d473888c24d01df0ab17a34b1`。V1 提出的选法交点、修正法偏差变号交点、真实几何两侧见证均已完成。单独解包 `git archive 49f707c9e3828c4d473888c24d01df0ab17a34b1:fin-tip-ledger--5fb1bc7f--p04`。使用 Python 3.12.14，实际运行：

```sh
python ledger.py bounds examples/cold.json --out ../bt
python ledger.py band examples/cold.json --tolerance .01 --out ../cold
python ledger.py replay ../cold
python ledger.py sweep --out ../sweep
cmp ../sweep/models.csv evidence/sweep/models.csv
```

冷基底案例返回等精度比 0.481283215988，修正法零偏差比 0.988494385137。第一个点的两种有符号误差分别为 −21.606991%、+21.606991%；两侧最优法确实从绝热换为修正。第二个点两侧修正法误差分别 +0.033732%、−0.033706%，Robin 热流均为负。修正法 1% 区间 [0.959512689045,1.018151364745]，绝热法为 [0,0.017203268427]。ρ=0.9 时修正法较优但两种方法都超限。重开逐文件一致，重扫仍有 30/60 个条件超限，热流误差图的变号及两侧 1% 指示与结果相符。

独立计算用 (sinh M+ρs cosh M)/(cosh M+ρs sinh M) 直接评估 Robin 热流，`brentq` 对 15 组登记几何分别求零偏差与等绝对误差根，距导出解析公式均小于 3×10⁻¹¹。15 个等精度根跨 0.443128928–0.498278900。对每组两近似在 ρ=0、0.1、0.43、0.46、0.5、0.6、0.9、1、1.1、4、100 上从双曲热流直接判 1% 容差，330 个判断与接口一致。

复查 Sparrow 与 Hsu 的护罩翅片阵列研究，端部与邻侧系数可因热流边界改变而耦合。当前公式在指定系数的一维模型内成立，数值、README 和图一致地把“热流幅值”和带符号的热流区分。实际短粗翅片的横向温差及真实换热系数仍需额外测量或高维计算。[Sparrow 与 Hsu，1981](https://experts.umn.edu/en/publications/analytically-determined-fin-tip-heat-transfer-coefficients/)
