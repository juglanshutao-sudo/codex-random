# P03 独立终验 A · 截圆的可辨识边界

批次 20261202-05fda3b412，create_batch，无 Dot。评审人为 /root/research_literature，未参与候选设计或研发，回报 /root。初评提交 ab7789a1f28111e1e0def91bc3c8317ae03723af；本次只读冻结提交 400f891132616240ba08d2d6ce8888180d53aaa0 的 section-urn--05fda3--p03。Linux x86_64，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判定：新认领与登记的四档实验均获支持，多档精确识别入口仍有一项须修。** 我独立查阅 claim P03/2（序号 1848，替代 P03/1）、修订 README、REVISION.md、sections.py、plan.py、design_study.py、归档粗箱输入、有限样本逐行结果和双档前作。旧问题与新增实验分别检验。

**A03-1 已关闭。** 前作 section-sphere-inversion--228c491e5f--p01 是已完成的双档尾计数＋抽样反演区间。新认领的目的／主流程转向检测截断下多档部分识别与候选补测，README 明示同仓前作及两者范围。独立从 examples/circles.csv 提取 200 个圆，152 个大于 1。由 q=(152/200)/sqrt(8/9)、p=q/(3−2q) 得大球比例 .580850080，使用 beta.ppf 两个等尾点再换元得 [.482748125,.684859252]，与 prior-infer.json 一致。12 箱新法 .549426937，仅在一个样本作方法对照。Wicksell 机制与直方图，分别与 [Reppel 等](https://onlinelibrary.wiley.com/doi/full/10.1002/zamm.201800287)、[Depriester–Kubler](https://www.ias-iss.org/ojs/IAS/article/view/2133) 的参照相符。

**A03-2 的双档见证已关闭。** 在冻结目录用 `python -B` 对初评三组半径及原边界重新调用 m.equivalent_populations(m.predict(p))[0]，两端相等，首档分别为 .500000002500、.499999999966、.999999000000，端点预测 TV 对应为 0、5.55e−17、0。此前的大权比错误、全区间误判及上下限倒置在这三组中均消失。

**新机制的独立验证。** `OPENBLAS_NUM_THREADS=1 python -B design_study.py --out /tmp/05f-lit-final-P03-study` 复跑后，exact.csv 和 finite.csv 独立复跑件分别与归档散列 c79bf4ba7c8ef2bf577b4bdf2bb493192206b2baf5356f11e1c49e5822ded35b、070a4ece78ecc0d553e5782745a5abd834859d56eefabf801ee8d901b1ca5541 一致。另行从长度 wᵢ=√(Rᵢ²−t²) 写出可见累计列 Fᵢ(c)=1−√max(0,Rᵢ²−c²)/wᵢ，枚举可见混合单纯形的各个支持子集，以独立的 np.linalg.lstsq 解 Σq=1、ΣqF=y，再将 q/w 归一。第一情景的旧区间、切 1 后、切 1.4 后、切 2.5 后依次为 [0,.913915609]、[.241118149,.422844358]、[0,.674456265]、[0,.913915609]。第二情景相应为 [0,.853687787]、[.064193065,.234619077]、[0,.767158710]、[0,.853687787]。第一、第二情景对 160/40 粗报告的兼容标志分别为真与假，报告给出的 DKW 数量区间为 [0,.968775959]。

我用上述独立 F 式核查有限样本 192 条记录的 384 组端点。均非负且和为 1；最大经验 CDF 距离超出理论带 ε 的量仅 3.33e−16，192 行全部包含真值 .35。给半径 [1,2]、边界 [0,.1,2] 和计数 [1000,0] 时输出 empty。标准 DKW 覆盖以独立样本为条件，有限重复频率不证明普遍覆盖。冗余高端界只提供来自最大档的固定条件尾比；形状真值和同批圆的补测预算约束在方案中保持区分。

**新发现 A03-F1，P03 负责人待修及复验。** sections.py 的 equivalent_populations 在 QR 中只拒绝相对对角位于 1e−13 与 1e−8 之间的情形，更小的非零对角也可能意味着数学满秩，却被无条件丢弃。以下为面向三个半径和三个箱的合法输入，可直接在冻结项目运行。

```python
from sections import SectionModel
m = SectionModel([1,1.0000000000001,3], [0,.5,.8,3])
p = [.35,.25,.4]
y = m.predict(p)
for ref in [None,p]:
    row = m.equivalent_populations(y, ref)[0]
    print(row["min"], row["max"])
```

两次均输出 0 和 0.599999999999974。用 70 位 Decimal、十进制精确半径和上述独立 F 式计算两行 (.5、.8) 的两个列差行列式为 −2.2970299814540410401e−15，非零。故每个可实现的精确 y 的数量组成均唯一，落在测量精度内的近似见证不能定义“精确”识别区间。对计划输入也可令 probabilities=y.tolist() 调用 plan.analyze 重现。建议保留物理上可证明的重复约束，对无法区分的数值秩返回 unresolved 或升精度；重新检查真实冗余 2.5 及以上双档、近邻三档案例。这个缺口不改变所登记两种四档情景的实测数值，但会给用户自备的近重合档位错误的结构性解释。已上报 /root。
