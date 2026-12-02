# 垂链量尺

给定两个固定锚点、链长和单位弧长的自重，计算一条柔性链在静止时的形状和受力。可以在链条上按等长贴标记，再用导出的坐标与悬挂后的标记逐个对照。左低右高时，最低点、最大弦距点和弧长中点可能位于三个不同位置。

![教学链条的等比例侧视图与沿链受力图](evidence/final-sheet/profile.png)

## 一次计算

需要 Python 3.10+、mpmath 和 Matplotlib。用现成环境时直接运行后两条命令。在新环境中可用 `python3 -m venv .venv` 和 `source .venv/bin/activate` 建立隔离环境。

```sh
python3 -m pip install -r requirements.txt
python3 -B slack_span.py examples/teaching-rig.json
python3 -B slack_span.py examples/teaching-rig.json --out output/board-01
```

第一条计算命令打印受力和误差范围。加上 `--out` 即在新目录生成两张 CSV、一幅 PNG 和核对报告。程序先完成数值核对和全部文件，再发布结果。指定已存在的目录会得到退出码 2。JSON 也可以从标准输入传给 `python3 -B slack_span.py -`。

教学算例取水平跨距 2.40 m、高差 0.65 m、链长 2.70 m、线重 1.96 N/m。沿链每 0.225 m 贴一个点，共 13 点。最低处距左端水平约 0.798 m，最大竖向弦距 0.474 m 出现在距左端约 1.236 m 处。左、右端向上的反力分别为 1.626 N 和 3.666 N，合计 5.292 N，等于整条链的自重。这些输入由本项目构造，未用实体链实测。

| 输出 | 读法 |
| --- | --- |
| [marks.csv](evidence/final-sheet/marks.csv) | 每行有从左端量起的弧长 `s_m`、坐标 `x_m,y_m`、张力大小 `tension_N`、朝右切线的两个力分量 `tangent_x_N,tangent_y_N` |
| [supports.csv](evidence/final-sheet/supports.csv) | `rx_N,ry_N` 为支座作用在链上的力。要读链作用在支座上的力，两项都取反号 |
| [profile.png](evidence/final-sheet/profile.png) | 左图采用等比例米制坐标，空心圆为等弧长刻度。右图给出张力大小及朝右切线的水平、竖向分量 |
| [summary.json](evidence/final-sheet/summary.json) | 包含实际最低点、整条延长曲线的顶点、最大竖向弦距、水平张力区间、积分和平衡残差及容差。`input_decimal` 保存原输入的十进制值 |

## 工况与单位

输入是 UTF-8 JSON 对象。以下六项均为有限数字。

| 字段 | 单位和含义 |
| --- | --- |
| `x_left_m`, `y_left_m` | 左侧锚点水平坐标、高程，单位 m |
| `x_right_m`, `y_right_m` | 右侧锚点水平坐标、高程，单位 m，右端 x 大于左端 |
| `length_m` | 两锚之间链条的总弧长，单位 m，必须大于端点直线距离 |
| `weight_N_per_m` | 每米链条向下的重量，单位 N/m，必须为正。质量线密度应先乘当地重力加速度 |

可选的 `segments` 给出等弧长段数，默认为 12，可取 1 至 10000 的整数。可选的 `length_uncertainty_m` 给出链长测量误差的非负半宽。固定锚点和线重后，区间内链长越大，水平张力越小。若区间触及弦长，报告中 `max_N` 为 `null`，表示可实现链长所对应的水平张力没有有限上界。

| 工况 | 运行后观察 |
| --- | --- |
| [实验板](examples/teaching-rig.json) | 长度 ±2 mm 对应水平张力 3.1955 至 3.2247 N |
| [整段单调上升](examples/outside-vertex.json) | 左端反力约 −1.863 N，实链的最低点位于左端，数学顶点位于跨外 |
| [接近绷直](examples/near-taut.json) | 3–4–5 m 端点几何、名义余长 1 nm，水平张力约 25.98 kN。若长度误差为 ±1 µm，区间的有限下界约为 821 N |
| [舍入到弦长](examples/rounded-taut.json) | 输入 5.000 m，未提供可分辨的正余长，程序退出 2 并解释为何无法给出有限张力 |

## 如何核对

```sh
python3 -B -m unittest discover -s tests -v
python3 -m pip install 'scipy>=1.10,<2'
python3 -B verify_oracle.py
```

前一项覆盖已知解析曲线、两侧跨外顶点、近直线、误差区间、被篡改的标记与支反力、非法输入和真实 CSV/PNG 导出。后一项用 SciPy 在弧长域独立求水平力和左端竖向力，再积分得到 21 个实际站位，从浅跨到深垂共核对 7 种工况。普通运行和单元测试无需 SciPy。[解析与数值方法](docs/mechanics.md) · [版本记录与原始数据](docs/validation.md) · [使用依据与参考作品](docs/sources.md)

## 适用范围

模型只含均匀、不可伸长、可自由弯曲且只承受拉力的单段链，两端固定，荷载沿实际弧长竖直向下，链条全长悬空。跨内最低点可能低于地面或实验台。使用前应对照净空，发生接触时需另建接触模型。链环尺寸、支座摩擦、附挂集中力、均布桥面荷载、轴向伸长、风流荷载和振动都需要相应模型。链长接近弦长时尤其容易受伸长和测量精度影响。本工具用于计算教学和理想模型比较。承载能力、锚固设计与安全系数需另作工程校核。

[独立评审、问题处理与复验](reviews/README.md)
