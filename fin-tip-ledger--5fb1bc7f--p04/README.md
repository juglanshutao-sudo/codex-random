# Fin Tip Ledger · 翅片尖端热流账本

**在 60 个预注册条件中，修正长度法有 30 个条件的基部热流误差超过 1%。** 如果尖端与侧面的换热系数相等，这一近似在 15 个条件下全部优于直接假定尖端绝热，误差均在 1% 内。尖端被保温时，直接使用绝热解已满足物理边界，修正长度则可能使热流估计翻倍。研究对象是给定系数的一维模型，各条件等权计数。

![修正长度热流误差图。四格分别对应尖端与侧面的换热系数比 0、0.25、1、4，横轴为 mL，纵轴为横向 Bi。橙色为高估超过 1%，蓝色为低估超过 1%，每格带有符号百分比。](evidence/corrected-error-atlas.png)

## 用自己的几何算一次

在本目录运行，Python 3.10+ 标准库即可。程序使用 UTF-8。示例的温度单位为 K，长度为 m，热流为 W。以下命令使用新的输出目录。

```sh
python3 ledger.py solve examples/pin.json --out runs/pin
python3 ledger.py replay runs/pin
python3 ledger.py solve examples/plate.json --out runs/plate
python3 ledger.py sweep --out runs/sweep
python3 ledger.py replay runs/sweep
```

打开 `runs/pin/summary.json` 看四种基部热流。打开 `profile.csv` 读取基部、控制体中心和真实尖端处的温度。可用文本编辑器把导出的 `case.json` 另存为 `insulated.json`，将 `h_tip_W_m2K` 改为 0，再运行以下命令。

```sh
python3 ledger.py solve insulated.json --out runs/insulated
```

对 4 mm 圆针、5 mm 长度、20 W/(m·K) 导热率的样例，尖端系数从 200 降至 0 W/(m²·K) 后，Robin 基部热流从 0.945247 降至 0.812999 W，修正长度预测保持 0.944827 W。矩形片样例把基底设得比环境冷，负热流表示热量从空气流向基底。两个样例均为指定参数的数值算例。

| 字段 | 含义 |
|---|---|
| `shape` | `circular` 圆针需给 `diameter_m`。 `rectangular` 矩形需给 `width_m` 和 `thickness_m` |
| `length_m`、截面尺寸 | 正值。长度沿翅片轴线 |
| `k_W_mK` | 常数导热率，正值 |
| `h_side_W_m2K`、`h_tip_W_m2K` | 两个独立给定的非负对流系数。零代表该表面绝热 |
| `T_base_K`、`T_air_K` | 非负绝对温度。尖端与侧面使用同一环境 |
| `cells` | 1 至 100000 的整数，控制一维等距控制体数量 |

`summary.json` 的 `err_*` 为有符号的 (估计值−Robin 基准)/Robin 基准，0.01 即 1%。`balance_W` 为有限体积的基部热流减去侧面与尖端损失。`balance_abs_fraction` 归一到有限体积基部热流。当热流分母为零，相应的比值显示为 JSON 的 `null` 或 CSV 空值。侧面对流为零时，尖端与侧面之比也为空。已存在的目标路径会返回错误，各次导出可单独保存。

## 基线与计算

恒定截面积 A、湿周 P、导热系数 k，令 θ=T−T_air，侧面系数 h，尖端系数 hₜ。控制方程 kAθ″−hPθ=0，有 θ(0)=θ_b 和 −kAθ′(L)=hₜAθ(L)。横向 Bi=hA/(kP)，m=√(hP/kA)，M=mL，β=hₜ/(km)。

- **Robin 解析基线**　q=kAmθ_b [tanh M+β]/[1+β tanh M]。温度剖面使用缩放指数，避免长翅片的 cosh 溢出。h=0 时以轴向导热与尖端换热串联的线性解计算。
- **实际长度绝热解**　取 β=0，长度为 L。
- **修正长度近似**　取绝热解，使用 L+A/P，温度仍在实际区间 [0,L] 采样。面积扩展相当于用侧面系数给额外面积分配散热。
- **有限体积**　单元中心到邻中心导通率为 kA/Δx，每个中心分配 hPΔx 侧面损失。基底到首中心为 2kA/Δx，末中心到尖端环境为半单元导热与 hₜA 串联。代码从尖端向基部逐行消元，再向尖端恢复温度。基部热流从入口导通率求出，侧面和尖端热损从恢复的温度逐项积分，二者可独立核对。

技术入口为 [fin_model.py](fin_model.py)。试验先冻结了条件、三个可被推翻的预测、误差方向和 1% 阈值。[预注册方案](protocol.json) · [初始算例脚本](v0_probe.py)

## 扫描与反例

固定直径 4 mm、k=20 W/(m·K)、基底/空气 370/300 K。由目标 Bi 得 h=4kBi/d，再用目标 mL 反求实际长度。组合为 mL∈{0.2,0.5,1,2,4}，Bi∈{0.001,0.01,0.05}，hₜ/h∈{0,0.25,1,4}，N∈{16,32,64,128}。模型误差在每个物理条件计一次，网格误差在每次有限体积求解计一次。

| hₜ/h | 条件数 | 修正长度误差更小 | 绝热法超过 1% | 修正长度法超过 1% |
|---:|---:|---:|---:|---:|
| 0 | 15 | 0 | 0 | 10 |
| 0.25 | 15 | 0 | 8 | 9 |
| 1 | 15 | 15 | 10 | 0 |
| 4 | 15 | 15 | 11 | 11 |

**最大高估**在 C09，mL=0.2、Bi=0.05、hₜ/h=0。热流从解析基准 0.776454 W 被修正长度法抬到 1.573419 W，误差 +102.64%。**最大绝热法误差**在相同 mL 和 Bi、hₜ/h=4 的 C12，绝热法低估 78.73%，修正长度法仍低估 56.90%。

C09 的有限体积相对误差绝对值随 N=16、32、64、128 依次为 0.002587%、0.000647%、0.000162%、0.0000404%。与此同时，两种解析近似的热流不含 N。全体 180 次相邻网格加密的热流观测阶 `log2(|e_N/e_2N|)` 为 1.9874 至 2.0000，240 次求解的最大归一化收支差为 6.03×10⁻¹⁵ 以下。近似选择与网格收敛须分别判断。

- [models.csv](evidence/sweep/models.csv) 列出每个物理条件、真实尺寸、系数、各解析热流及近似误差。
- [grids.csv](evidence/sweep/grids.csv) 可按相同 `condition` 与上一表连接，读取每次网格求解的能量收支与收敛阶。
- [threshold.csv](evidence/sweep/threshold.csv) 列出严格超过 1% 的每个条件及方法，同一条件可能占两行。[results.json](evidence/sweep/results.json) 保存分层计数、最坏记录、收敛阶范围。
- 直接检查 [针翅计算包](evidence/pin/summary.json) 或 [矩形片温度剖面](evidence/plate/profile.csv)。两包均可用 `replay` 重开。

## 如何复验

```sh
python3 -B test_ledger.py
sh reproduce.sh my-new-reproduction
```

第二条命令从零运行 V0、两个几何、修改输入、重算检查、全扫描以及七个测试。请提供尚未存在的目录。实测环境为 Linux x86_64、CPython 3.12.14。[命令实录](evidence/session.txt) 记录输入更改与重开的结果。自检覆盖独立双曲函数公式、单单元手算、无侧面对流、零热流、负热流、长翅片、异常输入、禁止覆盖、损坏文件及预注册预测。`replay` 对当前源码和输出逐字节核对；不同系统数学库可能在最后一个有效数字出现差异。扫描包由当前项目冻结的 protocol.json 重建。

图是静态科学印样。用 Matplotlib 3.10.8 运行 `python3 plot_scan.py evidence/sweep my-figures --alternatives` 可重新绘图；数值求解和复验不依赖 Matplotlib。三种备选组织分别显示阈值计数、单 Bi 截面曲线及一个条件的热流点图。第一种便于汇总，第二种呈现长度效应，第三种适合单条件解释。交付图选择分面阈值矩阵，让读者定位所有登记条件并读出误差符号和幅值。四种设计均用原始导出渲染并打开查验。[三种备选印样](evidence/alternatives.png) · [选定图](evidence/corrected-error-atlas.png)

## 参照、范围与授权

- Lienhard 与 Lienhard 的 *A Heat Transfer Textbook* 提供延伸表面方程与尖端边界。这里把基部热流与独立离散收支配对导出，便于识别离散误差。[教材 PDF](https://bpb-us-e1.wpmucdn.com/sites.mit.edu/dist/6/1810/files/2024/04/AHTTv600.pdf)
- 华盛顿大学课程的 Incropera 翅片资料给出修正长度规则。这里把它作为显式基线，扫描端部和侧面换热系数不同的情况。[课程材料 PDF](https://courses.washington.edu/mengr503/Fins_Incropera.pdf)
- *Analytically determined fin-tip heat transfer coefficients* 讨论了尖端系数与传热条件。这里把两个系数作为输入参数，尖端流场和系数仍待实验或更高维计算确定。[原研究摘要](https://experts.umn.edu/en/publications/analytically-determined-fin-tip-heat-transfer-coefficients/)

结果仅覆盖预注册离散点、给定系数和一维稳态模型。忽略辐射、接触热阻、温变物性和横向温度梯度。C09 尤其短，实际长度约 0.894 mm，直径为 4 mm；较强端部换热也可能使横向温度近似变差。本项目没有实物测量或三维共轭传热对照。源代码、数值样例、CSV 和图片均为本项目生成；第三方资料仅作链接引用。绘图使用 Matplotlib 随附的 DejaVu Sans。项目对外再分发按所在仓库授权处理。

[阶段记录](VERSIONS.md) · [选题及资料观察记录](research.json)
