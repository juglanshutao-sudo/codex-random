# 纹理偏角 · Grain Direction
当每像素只有 16 或 64 次亮度采样时，方向估计需要多准，才能把更多分层用在条纹变化最快的方向？这套图形学命令行实验生成带解析像素真值的纹理，改变方向误差的分布，再测量四种采样器的抗锯齿误差。面向渲染学习者及采样方法研究者。项目负责人为 20261201-7f42d6a9/P04/lead。

![一条周期纹理的解析像素平均与四种等预算重建](results/sample/render.png)

## 复现与改变条件

Python 3.12.14，单机 CPU。安装依赖后，在项目目录运行下列命令。完整实验默认生成 25,600 行逐条件纹理观测、102,400 个方法估计值（同一纹理跨角度配对）。

```sh
python -m pip install -r requirements.txt
python evidence/v0.py
python grain.py run --protocol protocol.json --out /tmp/grain-repro
python tests/audit_outputs.py /tmp/grain-repro
python grain.py render --out /tmp/grain-picture --budget 16 --angle 18 --frequency 0.71
```

`render` 中 `--angle` 是实际法线相对预估细分轴的有符号夹角，`--frequency` 是基频（周/像素）。分别导出五幅浮点 NPY 和一张 0–1 同灰阶对比图。将 `protocol.json` 复制到新路径并改变频率列表、采样预算、误差半宽、独立纹理数或种子即可重做一组比较。支持 4、16、64、256 等四的幂预算；较大预算增加内存和运行时间。

## 方法与观测

预估纹理法线沿像素的一条轴；真实方向是预估方向加误差。正方采样器按 4×4 或 8×8 格，各向异性采样器按 8×2 或 16×4 格，每格独立抖动一次。另有独立均匀采样和每纹理独立线性矩阵扰动加数字移位的二维 Sobol。相同预算和纹理下比较像素均值。单谐波在居中单位方窗内的精确均值为 0.5 + A sin(φ) sinc(f cos θ) sinc(f sin θ)，sinc 取归一化定义。多谐波逐项相加。法线接近方窗的水平或垂直轴；此处没有任意旋转且裁剪的采样网格。

误差**半宽** w 表示每个真实夹角从 [-w,w] 抽出，一个 w=45° 的试验包括许多小于 45° 的失配。每组预算各做八个单频和两个留出频率；留出纹理使用一阶与三阶谐波和独立相位。重抽以每个频率内完整纹理实例为单位，保留跨角度依赖；按频率等权。每分割和预算的十个角度共享一条近似 95% 同时带。详见[预设假设和判定规则](evidence/protocol.md)及[完整参数](protocol.json)。

![八频等权的误差曲线和配对差值同时带](results/design.png)

**随机试验仅部分支持预设假设。** 0° 时，设计集和留出集在两个预算下都支持矩形分层 MSE 较低；四种条件在 45° 以内都未获得确定的反向括区。64 点设计集在 30° 的同时带完全低于零，在 75° 完全高于零。其余三组在 90° 内无同时带确认的反转。括区表示两端优势相反，并不确定唯一过零点；图上小幅符号变化仍可能来自有限样本。完整[留出结果图](results/holdout.png)、[差值与区间](results/contrasts.csv)、[括区](results/brackets.json)与[逐频 MSE 和第 90 百分位平方误差](results/metrics.csv)可重查。

原始记录在 [trials.csv.gz](results/trials.csv.gz)，每行含分割、预算、频率、纹理编号、半宽、细分轴、相对/图像方向、相位、解析真值和四种估计；角度以度计、相位以弧度计。样点可由固定种子再生。每个预算的纹理样本独立，不能把预算间差当成逐样本配对。频率和波形都是人为指定，图像未作知觉质量测试或真实材质验证。

## 参照、范围与来源

- Singh 与 Jarosz 对采样谱方向性和收敛的研究促使我们保留逐频与方向误差。本实验只研究有限预算和预设纹理族，未估计通用采样谱。[Convergence Analysis for Anisotropic Monte Carlo Sampling Spectra](https://cs.dartmouth.edu/~wjarosz/publications/singh17convergence.html)
- Christensen 等人的渐进多重抖动研究比较了多种实用采样器。这里采用等点数随机、正方抖动及扰动 Sobol 对照，未覆盖渐进添加采样点的过程。[Progressive Multi-Jittered Sample Sequences](https://doi.org/10.1111/cgf.13472)
- Heck 等人把蓝噪声谱结构与实际混叠联系起来。本实验保存真实积分残差和灰阶重建，仍欠缺其蓝噪声采样器与自然图像评估。[Blue Noise Sampling with Controlled Aliasing](https://graphics.uni-konstanz.de/publikationen/Heck2013BlueNoiseSampling/index.html)

原创代码、程序生成数据和图片采用[MIT 许可证](LICENSE)。无外部素材或下载数据。NumPy 和 SciPy 为 BSD-3-Clause，Matplotlib 使用其 PSF 派生许可证；依赖经 pip 单独安装。使用 Python、NumPy 数组、SciPy QMC、Matplotlib 和 shell 验证。V0 的独立中点积分和分层覆盖结果见[原始日志](evidence/v0.txt)，V1 数据重建见[核验输出](evidence/v1-audit.txt)。独立批次评审由项目作者以外的评审另行执行。

## 总体风险与精细定位

随机区间较宽时，还可以对均匀及抖动分层方法先解析平均独立相位，再对方向分布做一维积分。在预定网格相邻异号的档位间定位总体差值的根，两个设计集预算的根分别在 **63.13°** 和 **51.79°**，两个留出预算分别在 **60.34°** 和 **52.55°**。这四个根都在预设的 45° 以外。相同随机分布下，三个格网与方向条件各额外 15,360 条独立模拟，理论值与样本均值相距均不到一个估计标准误。总体数值依赖本协议的频率权重及正弦纹理，无法直接推广到真实纹理或任意方向误差分布。

```sh
python population.py --protocol protocol.json --out /tmp/grain-population
python tests/check_population.py
```

参阅[推导与积分方法](evidence/population.md)、[逐频总体期望](results/population.csv)、[总体根的括区](results/population-crossings.json)、[反例与实测校验](evidence/v3-validation.txt)及[各阶段记录](evidence/stages.md)。

[独立审查、发现的问题与复验](reviews/README.md)
