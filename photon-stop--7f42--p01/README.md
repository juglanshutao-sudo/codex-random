# 光子停表 · Photon Stop

在一张含散粒噪声的计数图上，以 80% 的光子拟合图像，用另 20% 的光子选择 Richardson–Lucy 去卷积的停止步数，再用全部计数重建。这个研究工具面向低光成像实验者，既可以重建自己的计数图，也可以在已知真值的点对、窄线和台阶上测量停止误差。

**主要结果为仅部分获得支持。** 在 288 张独立留出图上，核宽正确时，自选停止比按光量校准的固定基线平均误差高 0.63%，95% 配对区间为 −2.19% 至 +4.03%，反驳预设的“至少降低 5%”。在低估和高估核宽 20% 的两组，平均增损上限均低于预设的 10%。这个组均值结论允许个别图像出现严重失效。

![一条低光窄线在第 64 步碎裂，右下图显示对象误差在第 3 步最低](evidence/failure/reconstruction.png)

上图是按 oracle 误差差距选出的最大失效例。完整图上有 1,176 个光子，其中 229 个用于选择。验证损失在第 64 步最低，原物体误差在第 3 步最低。两次重建的归一化 MSE 分别为 2.181 和 0.178。图像共用线性色标，超过共同显示上限的像素饱和，原始数值见 NPZ。

## 运行

在本目录下使用 Python 3.12。从空环境安装锁定的数值库，然后运行任选的入口。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python photon.py demo --family line --photons 0.5 --true-sigma 1.5 --factor 1.2 --seed 20 --partition holdout --out out/line
python photon.py restore evidence/example-counts.npy --sigma 1.8 --exposure 0.5 --seed 84 --out out/count-map
```

`demo` 的结构可取 `points`、`line`、`steps`。光量是每像素期望计数，核宽以像素为单位。`seed` 是分区内的样本编号。若提供测量数据，请使用二维、非负整数的 `.npy` 文件。可用 `--psf centered-kernel.npy` 提供二维非负、奇数宽高、中心对齐且总和大于零的核。输入图像使用周期边界，输出强度为估计计数除以曝光量。默认曝光量为 1。半整数背景扣除值、归一化浮点强度或有符号残差无法直接用于 Poisson 拆分。

每次运行输出 `images.npz`（原始、拟合、验证计数及全计数重建）、`curve.csv`、`selection.json` 和 `reconstruction.png`。`images.npz` 中的 `assumed_transfer` 为以像素 (0,0) 对齐的核的实数 FFT 半频谱。无真值模式的误差列留空。相同输入、种子和库版本可重现同一次拆分。零计数图会输出零重建，JSON 会给出选择无信息的标记。

## 复现实验

```sh
python -m unittest -v test_model test_entry
python probe.py
python experiment.py --out out/main
python experiment.py --boundary reflect --out out/reflected
python stability.py --main out/main --out out/stability
python audit.py out/main
python audit.py out/reflected
```

完整研究在 48×48 图像上使用三个结构族、三档光量和三种核宽。每个结构族和光量有 12 张独立开发图及 32 张独立留出图。三个核重用同一幅图和同一次拆分。固定规则在开发集锁定，按每像素 0.5、2、8 个光子分别选 1、3、8 步。另有固定 10 步、直接使用曝光校正观测、能看到真值的逐图 oracle。评价包含 13 个候选步数、完整数据重估的对象归一化 MSE、oracle 差距和窄线对比度。加 `--quick` 可先验证命令，只运行每档 2 张开发和 3 张留出图。

| 建模核宽 / 真实核宽 | 留出选择平均 NMSE | 调参固定平均 NMSE | 相对误差变化及 95% 区间 | 预设判据 |
| --- | ---: | ---: | --- | --- |
| 0.8 | 0.17007 | 0.16483 | +3.18%（+1.59% 至 +4.81%） | 支持增损 ≤10% |
| 1.0 | 0.15203 | 0.15108 | +0.63%（−2.19% 至 +4.03%） | 反驳降低 ≥5% |
| 1.2 | 0.14567 | 0.15158 | −3.90%（−11.20% 至 +7.01%） | 支持增损 ≤10% |

原始模拟独立生成，没有输入外部成像数据。Poisson 拆分成分的独立性条件于潜在真图，在多种核及停止步数之间重复使用同一图会产生相关性。区间按图像成对、按结构和光量分层重抽样，只反映本套留出场景的不确定性。输入假定已知空间不变 PSF、线性探测和 Poisson 计数。没有测试真实仪器、读出噪声、饱和、PSF 估计、非平稳模糊或临床图像。oracle 仅在候选的 1 至 64 步内最优。

## 边界与拆分敏感性

将真图四周各反射填充 12 像素后成像，裁回原始视野后抽样。重建将观测及其拆分分别反射填充，用原始视野评价验证似然，再用中央 36×36 区域评价对象误差。复制到外侧的像素只用于近似边界，未计作新的验证观测。这个次要实验重新校准同一方案的开发基线，三组相对误差依次为 +4.19%、+2.06%、−4.64%，判定与主实验一致。[边界实验原始结果](evidence/reflected/summary.json)

对每张主实验留出图另作四次二项拆分，包括原拆分共五次。低估、正确、高估核宽时，分别有 38.9%、71.9%、84.7% 的图像出现多个不同停点。在核宽高估组，平均五条验证曲线再选步，将对象平均误差相对原一次拆分降低 9.80%（探索性 95% 区间为降低 3.41% 至 18.50%）。上图窄线的五个停点为 64、2、1、1、3，均值曲线选择第 2 步，NMSE 从 2.181 降至 0.188。五次拆分共用同一观测，只以独立图像计数。此结果在同一留出集上探索，未经过第二套新数据确认。[逐图五次拆分](evidence/stability/split-trials.csv) · [所有候选损失](evidence/stability/split-nll.npz) · [探索性区间](evidence/stability/summary.json)

## 证据和出处

- [锁定的实验设计和四项参照](docs/protocol.md)记录阈值、分层和既有研究。Coakley 已用独立留出似然选择 EM 去卷积的停止点。本项目检验不同核宽下完整数据重拟合的误差，不主张发明新的停止规则。
- [逐图结果](evidence/main/trials.csv)、[27 个条件](evidence/main/groups.csv)、[逐候选曲线](evidence/main/curves.csv.gz)、[计数及二项拆分](evidence/main/acquisitions.npz)、[总体区间和判定](evidence/main/summary.json)。
- [数值验证](evidence/operator-tests.txt)、[独立探查种子](evidence/probe.json)、[失效图原始数组](evidence/failure/images.npz)、[真实文件入口运行记录](evidence/count-map/selection.json)。
- [阶段记录](docs/stages.md)。负责人为批次 20261201-7f42d6a9 的 P01 项目负责人。核心数值计算使用 Python、NumPy 和 SciPy，图像与曲线使用 Matplotlib。实现由本项目编写，未复制参照项目源码和图片。仓库中的项目文件适用仓库权利人声明；第三方依赖保留各自的许可证。

在原始计数归档中，键 `holdout_line_0.5_counts` 和 `holdout_line_0.5_fit` 是 32×48×48 整数阵列，首轴即 CSV 中从零开始的样本号。相减可得验证计数。分区、族、光量组成其他键。完整候选表中的 `sensor_nll` 为每像素平均 Poisson 负对数似然（省略与候选无关的阶乘项），排名与该观测的 Poisson 偏差相同。`line_contrast` 是沿线芯与侧带的 Michelson 对比度。与历史图像投影重建和 PNG 编码项目相比，本项目关注光子噪声下的调参风险和核错配。

[独立审查、发现的问题与复验](reviews/README.md)
