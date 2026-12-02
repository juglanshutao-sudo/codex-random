# P02 · V3 独立科研审查 A

**Verdict: pass。** 存储模型、输入量化/递推误差的分解及不合法初始协方差的处置符合其明确协议；新独立联合高斯整段条件化核验支持所用参考。V3 并未把 QR 的半正定结构等同于所有输出都更准确，也保留了共同输入下 Joseph 胜出的结果。没有发现阻塞性理论错误。

## 身份、版本与实际范围

- Reviewer：`/root/research_a`，role `A`，`implementation_participation=false`；2026-12-02 在恢复后重新进行的审查。
- reviewed_commit：`a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c`。
- reviewed_tree：`4d950e9ff9016be7d75deca8715a13ba43ab2895`。
- reviewed_source_sha256：`2b623e5872147170b6adf0e21e979bf9737cc77c311172504f67811f41ec0556`。
- 批次 manifest 包含 32 个非 bookkeeping 文件，全部当前磁盘 SHA256 与 canonical commit 相同。清单在 `research-a-v3/source-manifest.json`。旧 A 证据已丢失，未复造。

先实际看 `evidence/study/errors.png`，再读作者解释；最初观察保存在独立文件。四面板确实只代表一个条件，不能从图形独自推断输入/递推归因。随后读 P02 brief、REVIEW、README、原设计和 V3 protocol，完整读 `core.py`、`reference.py`、`experiment.py`、`attribution.py`、`study.py`，以及 V3 inputs/cases/CSV/dominance/summary 与 V1 逐步 gzip CSV。

本轮实际打开并读取 FilterPy `update/predict` 源码和 reference-use caveat，mpmath 的 binary representation/roundoff 说明、Python Fraction 的 float 精确值说明；又读取 pykalman 的 numerical-errors/factorization 节和 NASA TM-86847 的 RAINPAL 实际正文。没有把 NASA 1972/1987 两篇摘要当作已验证定理。来源如下：

- <https://filterpy.readthedocs.io/en/stable/_modules/filterpy/kalman/square_root.html>
- <https://mpmath.org/doc/current/technical.html>
- <https://docs.python.org/3/library/fractions.html>
- <https://pykalman.readthedocs.io/en/latest/#dealing-with-numerical-errors>
- <https://ntrs.nasa.gov/api/citations/19860003843/downloads/19860003843.pdf>

FilterPy 说明 QR 构造，但其保存的非对角块仍须乘创新因子的逆才能成为实际增益；本项目用三角求解正确完成该步。mpmath/Fraction 来源支持二进制值的精确提升；它们也不保证任意高精度算法自动正确，所以此次另构造数学路径。NASA 历史材料仅作数值稳定问题的实际背景，未用于移植性能数字。

## 理论和新执行

### P02-A3-C01：QR 块与“实际存储模型”

预测三角化 \([FL,G]\)，左因子乘转置给 \(FPF^T+GG^T\)。观测联合数组的协方差为

\[
\begin{pmatrix}VV^T+HP^-H^T&HP^-\\P^-H^T&P^-\end{pmatrix}.
\]

若其下三角因子为 \(\begin{pmatrix}N&0\\B&L^+\end{pmatrix}\)，则 \(NN^T=S\)、\(BN^T=P^-H^T\)，所以 \(K=BN^{-1}\)，不是 B 本身。生产 `solve_triangular(N.T,B.T).T` 的方向正确，因子符号调整为整列翻转，保持 Gram 不变。

V3 先读 fresh Tracker 的已保存数组：QR 的 P0* 是保存 L 的精确 Gram；Joseph/subtractive 的 P0* 是已舍入的 dense C。三个算法保存 G,V 因子，所以 Q*=GGᵀ、R*=VVᵀ 使用所存因子的数学精确乘积。预测中的有限精度 `G@G.T` 和 gain 中 `V@V.T` 属于递推算术；Joseph 的 `(K V)(K V)ᵀ` 又是另一条舍入路径，不能把一个预先舍入 R 强行当作各处共有的模型。这一界线与实际代码一致。

物理坐标转换使用保存的 binary64 D 的数学值；输入转换包括 F/H 的缩放及 dtype cast、观测摄入时 cast。QR 报给用户的 P 包含有限 Gram 重建，所以该部分归于递推项，符合输出口径。

### P02-A3-C02：独立整段观测条件化，不复用参考递推

新写 `research-a-v3/independent.py`。独立用 `float.as_integer_ratio()` 提升存储位值，在 110 位精度构造未条件化的整段状态/观测联合高斯：

\[
C_{ij}=F^iP_0(F^j)^T+\sum_{k=1}^{\min(i,j)}F^{i-k}Q(F^{j-k})^T.
\]

然后一次求解整段观测协方差 S，得到末步均值、Schur 补协方差以及最后一个观测块的增益。这条路径不使用生产 QR，不逐步执行 posterior 协方差减法。与实际 90 位参考对比了 raw e=4/r=.001 的 QR/Joseph × float32/64、dyadic QR/Joseph float32 和 rank-deficient QR float32；每项覆盖 desired/represented 两来源和第 1、4、16 步。

共 42 个三输出对照，最大相对差 **3.3848595571×10⁻⁸⁶**。这检查了参考模型、尺度还原和增益方向，而不仅是 C−A=(B−A)+(C−B) 的恒等式。全部细目保存在 JSON。

### P02-A3-C03：负 principal minor 不可称 Gaussian posterior

预声明扫描实际选到 a=.09。float32 Joseph 和 subtractive 的初始 dense C 精确行列式都是

\[
-488217/1125899906842624<0.
\]

这是**不定、非半正定**矩阵，并非所有特征值都负的“负定矩阵”。本轮用 Fraction 独立算出该数，两个生产轨迹都接受 16 步，但各自 48 行仅保留 total；input、arithmetic、cosine、closure 全部为空。没有制造一个 Gaussian B，也没有给特征值加 floor/jitter。保留 tolerance-based 原生产行为与识别 represented 模型无效之间的区别是正确的；前者不会使一个非 PSD 矩阵在数学上变合法。

### P02-A3-C04：原始数据重算与完整重跑

执行 `OPENBLAS_NUM_THREADS=1 python -m sqrt_observer attribution --out docs/reviews/research-a-v3/replay`。新生成 inputs、cases、attribution.csv、dominance、summary **五个文件逐字节相同**。36 个 case，560 accepted steps，1680 metric rows，1584 可归因 rows，2 个无效初始 dense covariance；唯一生产停止是 near-r0.001-e4/float32/subtractive 第 1 步，无 accepted prefix，已保留。

从 CSV 独立重新分组计数，所有 dominance counts 与保存 JSON 相同；dyadic 输入项为零，signed closure 为零。范数并非可加：1072 个有定义的 cosine 中 549 个为负，所以不把输入和算术范数简单相加。

| float32 covariance 条件 | 方法 | input 中位数 | arithmetic 中位数 | total 中位数 |
|---|---|---:|---:|---:|
| raw e4 / r=.001 | QR | 3.50686e−8 | 2.07369e−5 | 2.07067e−5 |
| raw e4 / r=.001 | Joseph | 5.49862e−8 | 2.71179e−3 | 2.71184e−3 |
| exact dyadic common model | QR | 0 | 7.80340e−8 | 7.80340e−8 |
| exact dyadic common model | Joseph | 0 | 6.89417e−8 | 6.89417e−8 |

raw 条件下两方法的 represented P0 不同，因此前两行不是纯算法的等模型因果比较。共同 dyadic 控制去掉该混淆后，Joseph 协方差误差更小，README 没有回避。V3 是短序列机制描述，无总体显著性检验。

从 V1 `steps.csv.gz` 直接重算时间中位数与配对比值：raw covariance H1=46.7931580959，normalized state H2=34.2834378910，各 8 对，分别支持/否定预设阈值。normalized 的 e 重复、covariance 的 seed 重复不构成独立样本，文档已明确，结论只在格点内。

## 执行记录、问题与限制

`independent.py` 最初用 mpmath 不支持的负起始 slice 取最后 gain block 而报 IndexError；修正为显式非负列索引后 exit 0。完整重跑与独立脚本均已完成，源码、stdout、JSON 和重跑结果放在 `research-a-v3/`。没有运行已有单测来代替独立验证，也没有改生产文件。

`findings=[]`。C01–C04 为稳定核验编号，不是人为制造的问题。未重跑全部 288 个 V1 轨迹；V1 结论从逐步 raw CSV 独立重算。未把七个选定条件的 block oracle 检查推广到所有可能输入。未审计大于三维的 exhaustive principal-minor 服务；该工具本身只承诺冻结小规模研究。未重新测 CPU 性能，也不作嵌入式实时性结论。90 位 reference 不是严格区间算术，但不同路径和更高精度的结果充分支持这组数值误差归因。

当前无需作者修复。后续改变存储方式、scaled conversion、reference 精度或输出 P 的口径，均须重做归因和 source 绑定。
