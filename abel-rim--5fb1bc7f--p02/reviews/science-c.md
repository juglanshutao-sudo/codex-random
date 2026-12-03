# 独立科学评审 C · 轴对称薄壳

## V1　登记实验复现，窄壳合成需修改

冻结提交 `fc129f15212868cc8a62c14478cbcb747a62968f`，`git archive 提交:项目目录` 提取到个人临时目录。Python 3.12.14、NumPy 2.3.5；独立积分用 SciPy 1.17.0。项目根目录运行：

```sh
OPENBLAS_NUM_THREADS=1 python rim.py study /tmp/abel-review-study
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -v
OPENBLAS_NUM_THREADS=1 python reviews/science-c-evidence/probe.py /tmp/abel-review-study
```

46,080 条观测、4,800 条逐次结果、240 条汇总及检验 JSON 均与冻结数据逐字节相同；六项自检通过。从逐次表重新分组，32 格 H1 的均值从 0.19325819 降至 0.11029915，64 格从 0.20164367 降至 0.09233047。两种网格的 H2 双壳判定均由 20/20 降到 0/20。反方向例子为无噪、间距 8 格、λ=1，32 与 64 格均为 20/20 可辨；20 行重复观测仅代表同一无噪输入。

**需修正的公开输入。** `python rim.py synth /tmp/narrow.csv --cells 32 --width .01 --separation 0 --noise 0` 在第 17 条射线产生 clean=0.0187341176。沿视线独立计算 2∫exp(−(√(b²+z²)−b)²/(2σ²))dz 得 0.0387088176。用消除相减误差的坐标变换，在壳宽的 16 倍截断积分。宽度 .65、.05、.01、.005、.001 格的相对低估分别为 0.0059%、1.52%、51.60%、98.24%、约 100%。最后一项的导出为 6.14×10⁻⁵⁵，连续参考为 0.0122384，解析中心格平均值仍为 0.00250663。固定每格 32 个子层中点漏采壳心，用户会将生成器误差当成反演失辨。登记宽度的结果仍可使用。

验收时对上述五种宽度独立核对连续积分。任何受支持宽度应给出有精度依据的中心弦观测；若实现限定最小宽度，超界应在写出之前明确说明范围。签署范围为合成、反演及协议内结果，未涉及真实仪器数据。

[原始检验及连续积分输出](science-c-evidence/v1-probe.txt) · [可执行独立积分](science-c-evidence/probe.py) · [重跑和自检](science-c-evidence/v1-run.txt) · [哈希](science-c-evidence/v1-hashes.txt)

## V3　最终冻结版本独立复验

**判定：通过。** 完整冻结提交 `65b2d1e79a074bc9c7a95bbf8e51911f43ba3830`。重新归档 V3 后重跑全部 46,080 条观测和 4,800 条试验，V1 的四个原始/汇总文件逐字节一致，新增 3,600 行峰形诊断也与冻结 V3 相同。

用 V1 自拟连续视线积分重新取得中心弦真值。宽度 0.01、0.005、0.001 格分别输出 0.03870800249、0.02736771878、0.01223815240，相对偏差绝对值均小于 0.00211%，V1 的严重漏采已修正。32 格公开入口接受宽度 0.001 与 32，0.00099 和 32.00001 均在生成文件之前拒绝。独立于生成数据构造两峰，谷值 0.7999999、0.8、0.8000001 的结果依次为通过、通过、浅谷；20% 临界点包含在可辨侧。重建观测独立判定程序核对全部 3,600 行，包括 32 格强正则下产生浅谷的五个种子。签署限于合成模型。

在独立归档副本的项目根目录执行（Python 3.12.14）：

```sh
OPENBLAS_NUM_THREADS=1 python rim.py study /tmp/abel-v3-retest && OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -v && OPENBLAS_NUM_THREADS=1 python evidence/verify_diagnostics.py /tmp/abel-v3-retest
python reviews/science-c-evidence/v3-independent.py
```

[项目复验](science-c-evidence/v3-run.txt) · [独立输出](science-c-evidence/v3-independent.txt) · [原始数值哈希](science-c-evidence/v3-hashes.txt) · [原窄壳独立积分对照](science-c-evidence/v3-original-counterexample.txt)
