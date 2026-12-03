# P02 · V1 独立复现与反例审查

独立复现评审人为 `/root/reproduction`。审查冻结提交 `2f3b0f2dd5346e19df8317681a61092338dc0695`（2026-12-02）。逐个文件以 Git blob 哈希与该提交的项目子树核对后复制至全新的临时目录。以下命令从该目录运行，评审脚本路径以随项目保留的名称表示。运行环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。使用单线程 BLAS 与独立可写的 Matplotlib 缓存。逐项比较脚本、审核算例和输出分别见 [repro-compare.py](repro-compare.py)、[repro-v1-check.py](repro-v1-check.py) 和 [repro-v1.log](repro-v1.log)。

## 原样复跑

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v
python run.py --full --out ../orig2
python report.py ../orig2 --family unequal --dim 2
python docs/reviews/repro-compare.py evidence/v1 ../orig2
python run.py --cloud samples/two_ports.json --ratios .02 --budgets 8 --out ../ex2
python report.py ../ex2
PYTHONPATH=. python docs/reviews/repro-v1-check.py
```

7 项测试通过。6,480 行逐项记录、2,160 行三项比较、540 行条件汇总的全部非计时字段一致，图像逐字节一致。其中 2,093 组三项全有有限结果。二点演示的精确值 0.8；直接核交叉项的边际 L1 偏差 1.6，原始代价 6.89338×10⁻³⁰，可行化代价 0.8。

## 新种子和解析反例

用此前未使用的种子 301–306 逐组重跑二维质量不均族。在 32 迭代、log 法、相对温度按 1、.1、.03、.01、.003、.001 排列时，六个种子的中位归一化超额依次为 .068050、.031880、.013033、.054367、.078178、.072238。六组的网格内最优温度全为 .03。

二维新反例取两端支撑均为 (0,0) 和 (1,0)，源质量 (.5−8×10⁻¹¹, .5+8×10⁻¹¹)，目标质量 (.5,.5)。必须跨距 1 搬走的质量正好等于两边第一点的质量差绝对值，因此解析平方运输距离为正 8.0000006619×10⁻¹¹。同坐标的一维最优运输给出这个正数，二维 HiGHS 路径给出 **负** 8.0000006619×10⁻¹¹。将源质量两个分量对调，二维路径也给正值。两边点坐标、质量都处在普通尺度，接近的是两个边际向量。

## 须修订的边界

`exact` 中允许负耦合分量到 10⁻⁸，远大于本例的真运输量。此例的精确基准有错符号，之后依赖基准的差值随之发生偏移。建议让低于数值分辨率的 LP 基准显示可信的界限，或以真正可行的耦合和匹配的对偶误差处理；单独把负值截断到零仍无法匹配已知真值。复审需覆盖双向的质量微扰和一般二维数据。
