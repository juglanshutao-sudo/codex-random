# P03 方法终验 · 通过

独立评审 `/root/method`。终验冻结 `8ae39c709dcd681615b0f52f3f6388aad7f0b200`，项目树 `534bd81b2f2006d1941745931c1e4ecfa29dea4e`，核对 53 个文件 blob。测试副本位于 `/tmp/e463-method/final`。使用 CPython 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8，所有输出均另存。

**初审两种输入已重跑。** 反相配置保持 `sizes=[128], doses=[30], amplitudes=[.12], primary=[128,30,.12], shifts=[4,8], trials=24, seed=30139, flat_control=false`，截止 0.2、条纹频率 0.375。运行 `python split_ring.py phase.json anti`、`python render.py anti anti.svg`、`python verify.py anti`。24 次反相观测范围仍为 −0.871965 至 −0.828911。直接解析导出的 SVG，第三次散点绘制中的 24 个标记中心 y=256.945–260.596，均在对应面板的裁剪区 y=96.768–276.541 内。A、B 两幅图的纵轴完整覆盖 ±1 的 FRC。全空条件以 32²、每像素 10⁻¹²、两次试验重跑，`python verify.py empty` 退出 0。四法均为 0 个有效值、2 个未定义值、2 个无交点；均值、中位数和区间均留空。

**V3 全相位实验。** 运行 `python phase_scan.py run examples/study.json phases`，四个归档数组 `frc`、`crossing`、`first_anchor`、`first_registered` 都与发布版本逐元素相等。独立读取第一张首图和九张配准后的伙伴图，按整数半径掩模选出第 48 环 304 个频点，使用二维全复数 FFT、复内积和两幅谱的欧氏范数计算九个 FRC，与归档 float32 的最大差为 2.13×10⁻⁸。另用 `15×0.12²×128²/(2×304)` 算出 λ，九个位移的余弦预测与原始试验均值最大绝对差为 0.00312836。从同一行第零列交点逐试次计算配对差，九组中位数绝对值最大为 0.0320459 环，与 README 给出的 0.0032 和 0.033 的近似上界相容。

实验对“条纹环相关随相位翻转”以及指定条件下首次下穿变化很小均有原始数据支持。研究使用固定目标、周期场、整数复位和共享首图；新增结果没有宣称截止估计等效或推及所有真实仪器。此范围内通过，初审两项均关闭。
