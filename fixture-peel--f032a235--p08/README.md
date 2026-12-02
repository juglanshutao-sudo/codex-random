# Fixture Peel · 双端口已知夹具去嵌

在矢量网络分析仪（VNA）的校准面之间测得一条器件曲线后，可用两段已知夹具的 S 参数，把参考面移到待测器件（DUT）两端。输入三份 .s2p 文件和两个物理端口号，输出可重新导入的 DUT、逐频重建残差及失败原因。负责人为本批 P08。

## 运行

在本目录使用 Python 3.10+ 与 NumPy。验证环境为 CPython 3.12.14、NumPy 2.3.5。NumPy 可用 `python -m pip install -r requirements.txt` 安装。

```sh
python -B fixture_peel.py examples/bench/measured.s2p examples/bench/ind.s2p examples/bench/right.s2p --left-outer 1 --right-outer 1 --out run-bench
python -B -m unittest -v
```

首次命令输出 `10/10 points recovered; 0 failed; run-bench`。打开 `run-bench/dut.s2p` 即可读出 1–10 GHz 的恢复数据；随仓运行制品见 [DUT](evidence/bench/dut.s2p)、[逐频诊断](evidence/bench/quality.csv)、[输入与参数记录](evidence/bench/summary.json)。再次运行时指定新的输出目录。

## 选择端口

从左至右的物理连接为 `VNA1 — 左夹具 — DUT — 右夹具 — VNA2`。两个 outer 参数都填写**各自夹具文件中、接分析仪那一端的端口号**。例如，两个文件都用端口 1 接分析仪时，两个参数均为 1，软件在右侧交换 S11/S22 和 S21/S12。若右夹具文件的端口 1 接 DUT，填 `--right-outer 2`。结果文件的端口 1 始终朝 VNA1。以接线记录确认方向，错接的模型也可能有很小的往返残差。

## 如何判断一个频点能否使用

每个频点按两个独立端口激励，在夹具内侧还原入射波矩阵 A 和出射波矩阵 B，求解 DUT × A = B，随后直接连接散射波重新生成测量数据。质量表中的 residual 是四个复数 S 参数中的最大绝对重建误差。left_cond 和 right_cond 是已定向夹具链矩阵的 2-范数条件数，excitation_cond 指内部激励矩阵 A。条件数与残差描述数值求解；实测精度还受 VNA 噪声、夹具表征和装配重复性影响。

默认 `--min-transmission 1e-12` 要求两个已知夹具的双向传输幅度大于该值，`--max-condition 1e8` 限制每段夹具的条件数，`--max-residual 1e-9` 限制绝对重建残差。这些值可按仪器的动态范围收紧。零传输或病态夹具会在对应频点给出原因。测量或 DUT 的正向传输可以为零。summary.json 记录实际解析字节的 SHA-256、频点数和首末频率。

|退出码|交付|处理|
|---|---|---|
|0|dut.s2p、quality.csv、summary.json|所有频点均通过|
|2|终端显示输入、路径或参数错误|按文件名、行号或频点修正后重跑|
|3|逐频诊断；有可用点时另存 dut-valid-only.s2p|对照失败频率；仿真器可能会跨缺口插值|

三个输入须具有一致的共同正实参考阻抗和相同的严格递增频点。读取 Touchstone 1.x 的单行九列 S 数据，支持 Hz/kHz/MHz/GHz、RI/MA/DB、选项缺省值、注释和非互易器件。频率按十进制单位换算后精确比较。此范围排除分端口阻抗、复阻抗、噪声块、折行记录、2.x 关键字和非 S 数据；请先按统一阻抗从仪器导出。输出使用 Hz、RI、17 位有效数字。

## 样本和验收

- [手算的两频点](examples/hand) 包含双向不同的 DUT。第一点测量的 S21=.24、S12=.08，已知夹具各传 .5、.8；第二点右夹具方向反转，测量的 S11=.012、S21=.30、S12=.06、S22=−.20。两点的 DUT 在 1e-10 内恢复 S11=S22=0、S21=.6、S12=.2。
- [混合基准](examples/bench) 将 scikit-rf 发布的 ind.s2p 当作已知左夹具。右夹具与 DUT 是原创复数模型。测量响应由六个端口波的联立方程独立生成。真实外部网络文件与合成整机响应的区别在此保留，未作台架硬件复测。运行 `python -B examples/make_bench.py` 可再生基准。比较输出与 expected.s2p 的四个复数元素，10 点最大差 5.98e-16。
- [验证记录](docs/iterations.md) 含往返误差掩盖不了的反例、符号修复与复现指令。程序为 MIT 许可，第三方样本另见 [scikit-rf 原许可](examples/bench/LICENSE.scikit-rf.txt)。

## 三个技术参照

1. IBIS 的 legacy 双端口数据顺序为 11、21、12、22；规范给出参数行默认值、顺序及噪声段识别方法。本工具限于传统共同阻抗文件，2.x 的混模和端口参考数据仍有差距。[IBIS Touchstone 规范，第 7–10、25 页](https://www.ibis.org/touchstone_ver2.1/touchstone_ver2_1.pdf)
2. scikit-rf Networks 教程以网络逆级联检验恢复值。本项目用独立的六波方程产生测量值；scikit-rf 还支持多端口、复杂互联和阻抗适配。外部样本的 Git blob 为 `70234dfc515caaf98bd050da97520f1e0eb91b01`，可用 `git hash-object examples/bench/ind.s2p` 核对。[网络级联教程](https://scikit-rf.readthedocs.io/en/latest/tutorials/Networks.html#cascading-and-de-embedding) · [原始双端口文件](https://github.com/scikit-rf/scikit-rf/blob/master/skrf/data/ind.s2p)
3. Keysight 的 Calibration Plane Manager 向用户询问夹具所接 VNA 端口及是否反转，指出其自建夹具文件的端口 1 靠分析仪。这里把同一决策编码为每侧必填的文件端口号。仪器软件还可把修正应用到校准集；本 CLI 只处理离线数据文件。[Keysight Cal Plane Manager，Apply De-embedding](https://helpfiles.keysight.com/csg/e5055a/S3_Cals/Cal_Plane_Manager.htm)

### 从测量端误差估算 DUT 端误差

quality.csv 的 noise_gain 是小扰动下从测量矩阵到 DUT 矩阵的最坏局部增益，两端均使用 Frobenius 范数。例如两侧匹配衰减器幅度为 0.22、0.03 时，S22 测得的幅度误差会放大 1/0.03²，即约 1111 倍，精确恢复零 S21 也会有这种敏感性。指定 `--max-noise-gain 100` 可把这些点列为失败并保留诊断，默认只报告数值。估算固定夹具参数并线性化测量噪声，夹具校准误差须另行评估。用 `python -B examples/check_sensitivity.py` 比较解析式与对四个散射量分别做的中心差分。[实测对照](evidence/v3-sensitivity.txt)
