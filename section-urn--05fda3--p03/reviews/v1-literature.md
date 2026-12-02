# P03 截圆偏差 · 独立研究评审 A

批次 20261202-05fda3b412，类型 create_batch，无 Dot，回报 /root。评审人为 /root/research_literature，未参加候选设计或项目研发。初评冻结提交 ab7789a1f28111e1e0def91bc3c8317ae03723af，目录为 05f-freeze-ab7789a1f2/section-urn--05fda3--p03。Linux 6.18.64 x86_64，CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判定。** 注册尺寸档上的模拟与粗箱见证支持文中列出的特定结果。接受域内其他合法输入能使“精确等预测范围”返回完全错误的见证。项目还遗漏同仓高度相近的直接前作。两项均须在后续冻结版本复验。

**文献与前作。** 我读了 DESIGN.md、README.md、sections.py、docs/evidence/README.md、examples/replicates.csv、coarse.json、fit.json 和示例圆；独立查到 Reppel 等的均匀中心高度与球截面分布、GrainSizeTools 的 Saltykov 展开，以及 Depriester–Kubler 的有限直方图参数最小距离方法。截中率随半径增长和截面几何都是已知机制。此处限定已知半径档，以自由数量占比配合截断和分箱约束，是对上述工具的具体教学增量。[Reppel 等](https://onlinelibrary.wiley.com/doi/full/10.1002/zamm.201800287) · [GrainSizeTools](https://marcoalopez.github.io/GrainSizeTools/) · [Depriester–Kubler](https://www.ias-iss.org/ojs/IAS/article/view/2133)

**发现 A03-1，责任 P03 负责人及批次负责人，待复验。** 以 git show 冻结提交中的 section-sphere-inversion--228c491e5f--p01/README.md 核实。该前作已针对同一类材料读者，通过已知两种球半径和同一批截圆估计三维数量占比，同时处理两种取样偏差，还报告 Wilson 与 Clopper–Pearson 变换区间。当前 README 的第一句及 DESIGN 对照不足以识别此重合。可保留的新问题是多档可见性、截断和粗箱结构不可辨识，并可直接以旧二档闭式法作同输入对照。取 examples/circles.csv 的 200 个圆，152 个截面半径大于 1。独立复算旧法 q=(152/200)/sqrt(1−1/9)，大球数量分数 (q/3)/(1−q+q/3)=0.58085008，新案的 12 箱得到 0.54942694。单次比较不建立两种方法的优劣。建议在 README、设计来源和批次差异记录中正面说明。

**独立读数。** 用 python -B 的 csv.DictReader 以 (classes,n,threshold,bins,repeat) 将 replicates.csv 逐次配对。等宽、未截断时两档 200 与 2000 圆的校正胜数分别为 24/32、32/32，平均数量 TV 为 0.046278/0.065625 与 0.011214/0.059234（校正／最近档）。四档 200 圆只胜 11/32，两法 TV 为 0.083111/0.063594。解析关系中，各档可见权重应正比于 R·sqrt(1−(t/R)²)。四档粗箱见证的数量 TV 为 1、两预测 TV 为 5.55e−17，单一测量通道不能辨识的例子成立。

**发现 A03-2，责任 P03 负责人，待复验。** sections.py 的 equivalent_populations 第 74–92 行将微小等式直接传给带容差 LP 后即输出极值。README 第 26 行承诺精确等预测范围。以下从冻结项目运行，利用独立 forward residual 检验每个极值。

```python
from sections import SectionModel, tv
for radii, edges, p in [
    ([1, 1.00000001], [0, .5, 1.00000001], [.5, .5]),
    ([1, 1.000001], [0, .5, 1.000001], [.5, .5]),
    ([1, 1e9], [0, 1, 1e9], [.999999, .000001]),
]:
    model = SectionModel(radii, edges)
    y = model.predict(p)
    bounds = model.equivalent_populations(y)[0]
    print(bounds["min"], bounds["max"], tv(y, model.predict(bounds["min_population"])))
```

第一组的两模型首箱概率相差 2.88675e−9，故该两档混合数学上唯一。输出 min=0、max=1、端点预测残差 1.44e−9。第二组输出 min=0.500000000399、max=0.499999999918，次序倒置。第三组真实箱分数约为 (0.000999,0.999001)，输出两个端点均为 (1,0)，预测 TV 偏差 0.999001。应通过稳定约束表示、显式残差检查及可靠的数值不确定状态避免输出伪见证，增加近邻档和大权比回归。应另测真正秩亏时能保持原四档粗分箱的宽区间。科学后果是不能用现版本为一般合法输入判断结构识别性。
