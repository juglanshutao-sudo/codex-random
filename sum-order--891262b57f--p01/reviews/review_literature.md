# P01 独立审阅 R1 · 实验设计与文献

审阅对象为提交 `51662bdf24381ff45941391a22750e950eb15d7b` 中的 PREREG.md、README.md、reduction.py、experiment.py 和 evidence/registered/。审阅者未参与设计或实现。初审结论为**主要门槛具有可证伪性，预注册与生成器有一处需要处理的差异**。

**独立检算。** 解压 observations.csv.gz，去掉 positive 对照，将每列十六进制值与 reference 比较。1,536 个案例中，ratio、mass、uniform 分别命中 604、613、606 次。按 (span, seed) 合并两族和四种次序的逐例配对差，在三个 span 内各自重抽 64 个种子。使用独立 NumPy PCG64 种子 990173 和 50,000 次重复，以百分点计，ratio 减 mass 为 −0.58594 [−2.08333, 0.91146]，ratio 减 uniform 为 −0.13021 [−1.43229, 1.17188]。两个上界均低于 5 点。另在 (16,0)、(64,7)、(256,63) 取出集中数组，用 `float(sum(map(Fraction, values), Fraction()))` 作独立真值，三组均与两个输入族和全部次序的原始记录相符。例如 (16,0) 为 `0x1.066512479f30cp+4`。

**文献核对。** 从 GitHub API 取下三份 blob，解包 base64 并自行计算 Git 对象 SHA-1。NumPy `828d16ee` 的 76、142 行记录成对求和与递归，Julia `01f51a33` 包含 sum_kbn，CPython `37e23ba1` 的 229–241 行比较精确求和和 fsum，三处均与表格相符。已有数值求和研究涵盖排序和与条件数相关的自适应精度，创新范围适合写成这项具体的四块名额对照。[NumPy 源码](https://api.github.com/repos/numpy/numpy/git/blobs/828d16ee635c75d5dcd66fc5fb4da5231a5a549a) · [Julia 源码](https://api.github.com/repos/JuliaMath/KahanSummation.jl/git/blobs/01f51a33852860e5f5faf32cd219ce5fbeba869d) · [CPython 文档](https://api.github.com/repos/python/cpython/git/blobs/37e23ba1cd0c81269c0bed1bc0fec6bc13166459) · [Higham](https://epubs.siam.org/doi/10.1137/0914050) · [Rump、Ogita 与 Oishi](https://epubs.siam.org/doi/abs/10.1137/050645671)

**R1-P01-1，影响注册结论的表述，待复核。** PREREG 第三条称从 [−跨度,0] 抽普通指数后小量“额外低 20 位”。reduction.py 中 `draw(span + 20)` 相对同一抽样又减去 36、84 或 276 位。两种分布在大跨度时相距很远。README 正确描述已运行的版本，但明确“注册结论”需要消除这处歧义。保留冻结协议，在独立产物中说明解释，并按字面 `draw(20)` 做同规模敏感性检验，分别报告两组结果。统计检算只验证现有实现的实验。证据覆盖预设指数、四种排列及一个分块尺度，无法单独识别块内误差与合并误差。

## 独立终审 · 2026-12-01 · 通过

R1 复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`。分别从 Git 树的对象提取旧版与候选版到全新临时目录。旧版 `51662bd` 的唯一生成式确实是 `draw(span + 20)`。新版本保留该入口和旧数据，明确写出两式并提供相对平移 20 位的入口。重新生成两份完整语料和两份逐案例误差分解，两个 observations.csv.gz、两个主 summary.json 和两套诊断目录与提交逐字节一致。小量照两种解释生成时，消去比、质量、均匀命中依次为 (604,613,606) 和 (594,593,606)，字面解释下相对质量的差变为 +0.06510 点，上界 1.36719 点。R1-P01-1 已关闭。

独立探针读取两种规则共 15,360 行诊断，以 Fraction 重建负号、十六进制系数和二次幂，逐行验证五个净误差之和等于合并误差。消去比策略在 V1 和字面版，单改精确合并分别挽回 315、345 个正确答案，反而丢失 91、74 个。字面版 16/6/concentrated/shuffled 的原树为 `-0x1.8a3986d4e36f8p+4`，精确合并为 `…6f7p+4`，前者与整串真值一致。两个“理想单块再精确合并”的命中数为 977 和 1,011。新增分析对这两份合成语料作干预诊断，无须假设两份样本彼此独立。终审签署：独立审阅 R1。

在本项目目录用全新临时路径复核；最后一条运行随审阅交付的探针。

```sh
work=$(mktemp -d)
python -B experiment.py study --tiny-rule below-floor --out "$work/floor"
python -B experiment.py study --tiny-rule relative-20 --out "$work/literal"
python -B diagnose.py --source "$work/floor" --tiny-rule below-floor --out "$work/a"
python -B diagnose.py --source "$work/literal" --tiny-rule relative-20 --out "$work/b"
cmp evidence/registered/observations.csv.gz "$work/floor/observations.csv.gz"
cmp evidence/literal/observations.csv.gz "$work/literal/observations.csv.gz"
diff -rq evidence/audit-floor "$work/a"
diff -rq evidence/audit-relative "$work/b"
python -B reviews/P01-probe.py
```
