# Alpha 独立最终复验 · V4

评审者 review_alpha。只读运行冻结提交 `f4f230c0005c9632fe8d68025972de995e9474a2`。评审结论为达标。此前零容差将极小但非零的份额变化错判成恒定；V4 按精确份额判断常量及近常量，正式输入范围内的独立反例现可正确区分。

**原缺陷。** 项目根目录运行 `python -B check_closure_edges.py`，9 例通过。对 a=1、b 分别为 10⁻²⁰⁰ 与 2×10⁻²⁰⁰、c=10⁻²⁰⁰ 的两行表，原表与缩放表均在零容差返回 r=−1、defined；默认容差均为 near_constant:a。阈值等号与真正恒定有分开检验。

**独立的非完美相关见证。** 将下表保存为 x.csv。对每项容差执行 `python -B closure.py x.csv --pair a b --scales 1e5000 1 1e-5000 --tol 容差`，检查包含全部三项的第一视图。

```csv
sample,a,b,c
x,1e5000,1e-5000,8e-5000
y,1e5000,3e-5000,2e-5000
z,1e5000,5e-5000,1e-5000
```

评审用 Fraction 直接除以原始精确行和，再按三个行对的差分求和：r 的符号取 ΣΔxΔy 的符号，r²=(ΣΔxΔy)²/(ΣΔx² ΣΔy²)。独立值为 +0.7205766921228921。容差 0、1e-10001 均返回此值；5e-10000、1e-12 均报 near_constant:a。四次缩放结果均同原表，三个序列化分母以 Decimal 解析后与精确行和完全相等。该检查不依赖产品的均值中心化代码。

**原研究及来源。** 运行 `python -B reviews/alpha-check.py`、`python -B covariance.py`、`python -B check_proportions.py`、`python -B verify.py`、`python -B probe.py 新目录`、`python -B check_bls.py` 全部退出 0。159 点首个强反转 k=50，111 个达标；组内 −0.00348952 加组间 +0.01499664 等于总体 +0.01150711。Aitchison 土样仍为 +0.5、−1。完全比例 VLR 为零，相近比值分别为 3.3333×10⁻⁶³、5×10⁻¹⁵⁷。重用上轮独立下载的 BLS 2023 表 2 HTML，以本次脚本重新抽取 20 项数值与发布 CSV 逐字节一致（CSV SHA-256 `723986329b9215ff22c0b59d44fee79ab48f970ca78ac11dbf3284e671eca6a4`）。三种 BLS 分母所得相关为 −0.98140008、−0.80520721、−0.92156951，VLR 均为 0.06911934。[BLS 原报告](https://www.bls.gov/opub/reports/consumer-expenditures/2023/home.htm)

展示份额按 16 个有效数字舍入，极端例须用原始输入和精确分母复核。高精度有理数运算的规模与耗时尚未测量。BLS 五行是收入分组的均值，不能据此推断单个家庭的相关性。
