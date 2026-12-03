# P01 文献与研究结论终验

独立评审甲 · 2026-12-03 UTC · **通过本角色复验**。冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，项目树 `8c8b647dba560071a8d874c67a7c89b31c416d60`。在 /tmp/c42-lit-final 的 Git blob 校验副本执行，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0，OPENBLAS_NUM_THREADS=1。

- **平滑网格反例闭环。** `python -B lab.py audit --out /tmp/c42-lit-final/p01audit` 输出 `32 cross-mesh checks, 1836 two-span checks, 2 rejected ill-conditioned grids`。三张 CSV 均与归档逐字节相同。A=.6 的平滑映射在 N=96 的两个固定模态得到带符号误差 −5.11654842884e−5、+2.83320951013e−5，末段阶 1.99942049、1.98314023。初审所见的反例已进入主叙述。另一个平滑族属于同一正弦映射的邻近振幅，结论依据是存在反例，并未以两者证实所有平滑族必为二阶。
- **有限弦中点与频带跳变。** 重新按单元差矩阵 G 和绝对值矩阵 S 装配 K=Gᵀdiag(1/d)G、M=Sᵀdiag(d/4)S+Gᵀdiag(d/12)G、D=diag(Sᵀd/2)，再划去固定端列，以稠密广义本征值直接比较 `periodic_ratios`。新测 (N,ε,a)=(2,.73,.31)、(22,−.4,.71)、(74,.77,.29)，所有模态频率比的最大绝对偏差分别为 0、3.33e−15、1.15e−13 以下。N=2 仅有中心解。新增解释明确区分低支、高支和中心解。
- **带内选网。** `python -B lab.py plan --family alternating --amplitude .5 --through-mode 8 --max-elements 40 --max-error-pct 1 --out /tmp/c42-lit-final/p01plan` 实测 10 个候选，N=26 的最差模态为 8，误差 1.19221418%，N=28 首次通过。该最小值限于枚举的网格族、物理模型和误差目标。`python -B verify.py` 的 10 项测试全部通过。

Ainsworth–Wajid 提供长波混合质量背景；Wess 支持 P1 质量装配；INF5620 的时空离散与边界没有被直接拿来充当半离散固定端解。文献和自有推导的适用边界清楚。测量噪声、时间步进误差和任意网格族的锋利误差界仍属范围外。本角色无重要未闭项。[机构库摘要](https://strathprints.strath.ac.uk/28107/) · [Wess §5.3](https://markuswess.github.io/waves/explicit_methods/mass_lumping.html) · [INF5620](https://hplgit.github.io/num-methods-for-PDEs/doc/pub/web-INF5620/fem1D_project.html)

## V4 补验 · 单位缩放及可表示频率

2026-12-03 UTC。冻结提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`，项目树 `ff7ed9d786f845c6b7c2286d7f1c229da381e2e9`。在 /tmp/c42-lit-v4 的逐文件 Git blob 校验副本运行，沿用上列 NumPy、SciPy 环境和单线程设置。

在 `python -B lab.py spectrum --elements 10 --weights 0 --length L --speed L --out 新目录` 中依次取 L=2⁻⁹⁷⁰、1、2⁹⁷⁰；三个完整谱均成功生成，第一和第九阶频率逐值相同，分别为 0.4979463676217804、3.1439096327989544 Hz。所测形状、c/L 与网格均相同，结果符合固定端弦的量纲关系。`python -B verify.py` 的 11 项通过。既有长波与网格结论仍成立。

**V4 留项。** N=4、L=1、c=1.1e308、a=0 和 N=2、L=.375、c=1e308 均返回状态 2，报 `frequency outside floating point range; rescale physical units`。两种最高连续频率分别仅为 1.65e308、1.33333333333e308 Hz，均在 float64 正规数范围，集中质量的离散频率更低。前一例先乘模态序号，后一例先算 c/L，均可在最终结果之前溢出。同等比例单位缩放已经闭环，频率换算的可表示域仍待新版复核。

## V5 终验 · 高频换算留项关闭

2026-12-03 UTC，**通过本角色的 V5 复验**。冻结提交 `04bd91d5347b35537fcce5f34379d6a4b52f389b`，项目树 `dbb250b37da50efd35613b6b4e5c2dd079fd1588`。在 /tmp/c42-lit-v5 的逐文件 Git blob 校验副本运行，用 mpmath 1.3.0、90 位精度独立计算连续频率 cm/(2L) 与均匀集中质量频率 cN sin(mπ/(2N))/(πL)。按 V4 留项的命令，保留全部模态。

|N、L、c|最高连续频率 Hz|最高离散频率 Hz|全谱两类频率最大相对偏差|
|---|---:|---:|---:|
|4，1，1.1e308|1.6499999999999999e308|1.2939519509012862e308|2.52e−16|
|2，.375，1e308|1.3333333333333333e308|1.2004217548761413e308|1.29e−16|
|8，7，1.7e308|8.5e307|6.065476647531568e307|2.86e−16|

三组命令退出码均为 0。反向控制 N=4、L=1、c=1.7e308 的第三连续模态 2.55e308 Hz 确实超出范围；请求全谱返回 2 且未创建输出目录。`python -B verify.py` 共 13 项通过。V4 留项关闭，单元公式、空间离散色散和网格族结论的适用条件保持成立。
