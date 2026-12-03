# P01 独立问题与文献终审

**有条件通过。** 评审人 /root/research_sources，审阅提交 `e632b078`，2026-12-03 UTC。原登记的静水平衡、地形背景与网格假设获得支持。V3 已用独立湿台阶模型量出了初审发现的传输偏差，原 HLL 参照仍只承担配对数值基准的角色。

从提交取出源码及证据，重跑 `python -B verify.py`、`python -B verify_wave.py`、`python -B reviews/sources-probe.py`。210 行登记矩阵通过 H1–H3、质量、水深及平底 Ritter 检验。核对 V2 奇数格几何表和 V3 180 行湿台阶长表。原 64 格观察、0.8 m 湿台阶、0.55 s、10⁻⁵ m 脉冲的独立解析下游峰值仍为 9.27874×10⁻⁶ m²/s，512 格与 2048 格 HLL 分别低 33.91% 和 30.21%。2048 格独立线性特征法的下游相对剖面误差为 1.97%。V3 图上两条加密曲线与逐格图同时呈现这个差异。

Audusse 等式 (2.9)–(2.14) 支持原静水重构。新增比较使用两个湿区特征值及界面水面、流量连续条件。Clawpack 对异质介质的中间态推导可核对特征匹配的代数；本项目以浅水方程重推两侧速度与物理变量。[静水重构原文](https://perso.math.u-pem.fr/bouchut.francois/publications/hydroproj_published.pdf#page=3) · [Clawpack 异质界面](https://www.clawpack.org/riemann_book/html/Acoustics_heterogeneous.html)

独立增加 0.64 m 台阶、2×10⁻⁵ m 振幅、0.613 s，64 个观察格每格取 2048 个中点。V3 解析单元平均与独立积分最大相差 1.034×10⁻¹³ m²/s。在求解格数 256、512、1024 下，HLL 的下游相对误差为 29.88%、24.22%、20.97%，特征法为 15.31%、8.34%、4.35%。这些结果支持后验湿台阶边界；固定五档格数无法决定渐近极限。两侧有水、弱扰动及反射到达前是独立模型的适用条件。静水露顶岸、强波和实体水槽实验仍需其他真值。

从项目根目录运行 `python -B reviews/sources-final-check.py` 可重放新增条件。[独立代码](sources-final-check.py) · [本次实测](sources-final-output.txt) · [V3 原始结果](../evidence/v3/wet-step.csv)
