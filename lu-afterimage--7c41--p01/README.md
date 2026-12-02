# LU Afterimage · 混合精度回代实验

一份可以换矩阵、重做测量、保留失败样本的数值实验。观察已经舍入成 FP32 的 LU 因子，能在多大范围内借助 FP64 残差将解带回双精度附近。P01 属于批次 20261201-7c41e938，负责人为 /root/p01。

## 复现

需要 Python 3.12 以及 requirements.txt 中锁定的三个科学库。输出目录须为新路径。

```sh
python -m pip install -r requirements.txt
python v0.py
python afterimage.py solve example.json
OPENBLAS_NUM_THREADS=1 python afterimage.py experiment results
python -m unittest -v
```

用自己的 JSON 系统替换 example.json。A 为有限实方阵，b 为相同长度的向量，支持 1 到 128 阶。命令打印每一步的规范化后向误差、相对和绝对前向误差。可用以下命令仅生成特定压力组。FP32 因子奇异和输入超范围都有单独状态，能算出的 FP64 对照仍保留。

```sh
python afterimage.py experiment pressure --sizes 16 --conditions 1e8 --seeds 0 1 2 --steps 12
```

## 假设与方法

对两个维度 16、32、条件数 100 和 10000 的稠密矩阵，预期至少 90% 的实例在最多六次修正后，同时达到规范化后向误差至多 1e−13 和相对单精度初值至少百倍的误差下降。压力组条件数另设为 1e6、1e8、1e10。各组同用种子 0–11，适用于同一个合成族；未做真实工程矩阵抽样。

每个种子通过 QR 生成左右正交基底，奇异值在 1 和条件数倒数之间对数等距。矩阵与右端项先生成 FP64 数组，并按小端双精度字节记录 SHA-256。FP32 带部分选主元 LU 分解只做一次，基线和所有修正复用相同因子。计算 r=b−Ax 与更新 x 在 FP64 下进行；把 r 转为 FP32，再求修正。相邻向量完全相同时提前结束。出现重复向量形成非平凡周期时，记录首次周期的起点与长度，仍按预算测量终点，以保留既定比较口径。直接 FP64 求解与混合方法使用相同的 A 和 b。

70 位十进制的 mpmath 解以已输入程序的浮点数为数据。每个候选解的后向误差为 ‖b−Ax‖∞/(‖A‖∞‖x‖∞+‖b‖∞)，分子用高精度复算，防止测量重复算法自身的残差舍入。前向误差以相同问题的高精度解为参照。真解为零时相对前向误差留空，同时报告绝对误差。初解已精确的试验不能证明有百倍改善。

## 当前实测

| 维度 | 1e2 | 1e4 | 1e6 | 1e8 | 1e10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 16 | 12/12 | 12/12 | 12/12 | 4/12 | 0/12 |
| 32 | 12/12 | 12/12 | 12/12 | 1/12 | 0/12 |

主组 48/48 满足双门槛，假设在声明的固定样本上获得支持。1e8 时仅 5/24，1e10 时为 0/24。小后向误差并不能保证病态问题的解有足够有效数字。每个种子跨条件组共用基底，不能把组间观察视作独立重复；不同 BLAS 或随机生成器版本可改变具体矩阵和成功率。这里没有测定高性能求解器的吞吐量。

[运行条件](evidence/default/manifest.json) · [逐实例状态](evidence/default/trials.csv) · [逐次误差](evidence/default/trace.csv) · [分组计数](evidence/default/summary.json) · [自定义系统示范](evidence/example-trace.json) · [边界测试](evidence/tests.log)

## 已查看的参照

| 实际阅读材料 | 对照的具体能力 | 本实验的范围 |
| --- | --- | --- |
| [LAPACK DSGESV](https://github.com/Reference-LAPACK/lapack/blob/master/SRC/dsgesv.f)，blob e9b4254f | 混合求解、迭代终止和双精度后备 | 分别报告两个求解路径，保留低精度失败 |
| [SciPy LU](https://github.com/scipy/scipy/blob/main/scipy/linalg/_decomp_lu.py)，blob 4fdcb688 | GETRF 主元记录、奇异警告与因子复用 | 使用 SciPy 的实现，不测底层因子化性能 |
| [mpmath 矩阵算法](https://github.com/mpmath/mpmath/blob/master/mpmath/matrices/linalg.py)，blob 716ef9eb | 任意精度参照及近奇异判断 | 以 70 位复核同一舍入输入；病态到超出该精度的系统返回无法解析 |

Python 实现与输入示例为本项目原创。运行时通过公共 API 调用 NumPy（BSD-3-Clause）、SciPy（BSD-3-Clause）及 mpmath（BSD-3-Clause）。未随项目分发这些库。

## 实质迭代

- V0 用可单独执行的二阶系统验证因子、修正、残差、更新的数据类型，并对照独立高精度求解器。一次修正把绝对前向误差从 3.11e−7 降至 1.07e−13。[探查结果](evidence/v0.json)
- V1 实现两条 CLI 路径、配对条件数扫描、120 个实例、逐步高精度验证及奇异/零系统测试。压力组证实固定六步的适用范围有限。独立评审与深化记录随实际复验补入。

- V2 根据三位评审的反馈，原始表增加首次同时跨过两个门槛的步骤、是否在终点仍达标，以及短周期和预算终止诊断。默认 120 例完整重跑，主组与各压力组通过数保持一致。共 77 例跨线，终点失守数为 0。默认样本均用满六步且无重复向量。独立评审给的二阶主元测试从步骤 2 起进入二周期，预算 6、首次达标在步骤 1、终点仍达标。可用下列命令独立检查。[输入](evidence/cycle-input.json) · [输出](evidence/cycle-trace.json) · [三个独立评审](reviews/)
- V3 新增逐分量后向误差 omega，每行以 |rᵢ|/(Σⱼ |Aᵢⱼ||xⱼ|+|bᵢ|) 衡量，取最大行；分母为零意味着本行残差也为零。它帮助识别因方程尺度差异被全局范数掩盖的错误。把同一个二阶系统第一条方程乘以 2⁻⁴⁴，固定候选解漏掉第一分量，规范化后向误差从 0.5 降至 2.84e−14，逐分量后向误差和相对前向误差均保持 1。这个诊断是补充指标，预注册门槛和样本分组仍使用原定义。[行尺度反例](evidence/row-units.json)

```sh
python afterimage.py solve evidence/cycle-input.json
python diagnosis.py
```

[独立评审与复验](reviews/README.md)
