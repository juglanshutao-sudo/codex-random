# P04 圆窗里的点｜方法与实现初评

独立评审 B（方法与实现），create_batch 20261202-05fda3b412。未参与该项目研发、候选方案设计及图审。冻结提交 ab7789a1f28111e1e0def91bc3c8317ae03723af，来自 /workspace/scratch/05f-freeze-ab7789a1f2；运行目录为单独拷贝 /tmp/05f-method-B。环境 Linux x86_64，Python 3.12.14。所有下述实测均为本轮初评，修订版须另行复验。 NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

## 重复单位与独立核算

阅读 DESIGN.md、README.md、window_grain.py、check_lenses.py、v0_check.py、tests/test_window.py、results/comparisons.csv 和三个原始计数 NPZ。每个尺寸的32对独立图是推断单位；同组两种模型各 m² 点，并共享窗心。每图两批各512个窗估计给定图的条件方差。检验对每组先做抖动减均匀、再跨图计算 df=31 的 t 上界。8 次预定检验对所有尺寸共同 Bonferroni 调整。模型均值标准误与窗心 Monte Carlo 误差来源区分正确，范围限定为选定尺度与 t 近似。

运行 `python -B -m unittest discover -s tests -q`（6项通过）；`python -B v0_check.py` 的镜像中点积分与两圆交叠公式差 0.000028804。独立从各 counts 的最后“窗心”维度（选取半径后）去均值，平方和除 511，批间平均、每组配对，使用 scipy.stats.t.isf(.05/8,31) 重算；8 个上界从 −274.68705283 到 −7.58103344，与 CSV 最大差 5.69e−14。8 个比值从 0.0352161 到 0.1868050。另以方框内两独立均匀点的位移密度 (1−|dx|)(1−|dy|) 在圆盘上积分，裁边均值与 Nπr² 的比值是 1−8r/(3π)+r²/(2π)；r=0.5 时 0.6153756，三个尺寸冻结计数得 0.6126002、0.6150941、0.6147131。主实验与参照相符。

另外完整重跑 `python -B window_grain.py scan --out /tmp/05f-method-B/p04-replay`，32 组×3 尺寸，诊断警报 0，校正上界 8/8 小于零。三个独立重建的 NPZ 的所有 counts、radii 数组均与冻结件逐元素相同。绘图期间产生字体缓存目录只读提示，扫描退出 0。

## M1 inspect 的半径主键在 CSV 中发生合并｜轻微，待作者修订复验

window_grain.py:201 导出半径采用默认六位有效数字 `:g`。运行 `python -B window_grain.py inspect examples/seam.csv --radii 0.11000001 0.11000002`，两行半径都是 0.11，末列解析方差却分别是 0.127010917 与 0.127010942。读者把结果按 radius 导入其他表时无法还原正确的尺度。扫描主表保存足够精度。责任人 P04 CLI 实现者。建议以舍入后可回读为原浮点数的形式输出半径，用此对相邻半径实测 CSV 各自的键。预登记八尺度的结论通过方法初审。
