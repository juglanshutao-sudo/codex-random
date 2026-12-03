# 退磁分量窗

从同一块岩芯标本的逐步退磁测量中选取两个处理界限，判断这段剩磁的方向，以及移动界限是否会改变解释。面向已有标本坐标分量表的古地磁实验人员。命令行一次生成一张等比例 Zijderveld 正交图和一份可追溯到输入行的 JSON 和逐点核查用 CSV。

![eba24a 的 20–80 mT 选窗。橙叉标出用于演示敏感性分析的 30 mT 暂时留出点。](evidence/v3-eba24a/zijderveld.svg)

## 运行

使用 Python 3.10+。先在项目目录执行以下命令。已安装 NumPy 和 Matplotlib 的环境可以直接运行第二行。

```bash
python -m pip install -r requirements.txt
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --out my-fit
```

打开 `my-fit/zijderveld.svg`。实圆表示水平分量，空圆表示垂直分量，灰方块表示窗口外行，橙叉表示窗内排除的测点，两条虚线是同一条三维拟合线的投影。在 `fit.json` 中读 `fit` 的角度、`sensitivity` 的四种单步移动和 `measurements` 的逐行标记。例中 7 行的 D 为 310.7337°，I 为 +40.3370°，MAD 为 4.1083°，DANG 为 10.0490°。全 13 步的 MAD 达 13.3843°。这组差异使研究者能回到低场段检视叠加分量。

需要复核某个可疑点时可执行下例；理由为演示用，并非对公开样本质量的判断。导出只写入新目录。先修正输入、换一个路径即可重跑。

```bash
python -B demag.py examples/eba24a.csv --specimen eba24a --window 20 80 --exclude '8=演示：暂时留出 30 mT' --out omit-30
```

### 从图形追到原始行

直接打开 SVG，在支持原生 SVG 标题的浏览器中悬停对应点，可读原始 CSV 行号、处理量、H 或 V 投影坐标、采用状态与全部排除来源。H 是 (北, 西)，V 是 (北, 上)。纸面图以短引线标注首末有效步和最多三个窗内排除步。图形重叠或查看器没有悬停提示时，从同一输出目录的 `points.csv` 按原始行号查坐标和原因。每一原始行各有 H 和 V 两个标记，具有相同处理量的重测行保留各自行号。

在[留出样本的坐标表](evidence/v3-eba24a/points.csv)中，r8 是 30 mT，橙叉所示 H 坐标约 (1.49349×10⁻⁵, 2.22254×10⁻⁵)，该行标记为人工暂时留出。用[该次拟合报告](evidence/v3-eba24a/fit.json)与前述全七点结果对照，MAD 由 4.1083° 变为 4.3790°，DANG 从 10.0490° 变为 10.9386°。图例中的窗外方块仍显示原测量轨迹。

## 整理自己的 CSV

UTF-8（可带 BOM），逗号分隔，表头如下。表头计为第 1 行。

```csv
specimen,method,step,x_north,y_east,z_down,quality,reason
Core-17,TH_C,100,15,20,-25,good,
Core-17,TH_C,200,12,16,-20,good,
Core-17,TH_C,300,9,12,-15,good,
Core-17,TH_C,400,2,3,40,bad,instrument jump
```

- 输入可含多个标本。所选标本只能有一种处理方法，交变场用 `AF_mT`，热退磁用 `TH_C`。处理量须按原始顺序非递减。界限含端点，须与实际处理量一致。
- 同一标本的 X、Y、Z 分别作标本北、东、下，使用同一种向量单位。D 从标本北向东顺时针，I 向下为正；地理方向需要研究者预先转换输入。图上的北水平向右，西与上沿纵轴向上。
- 重测的好行各有一个权重。处理量相同的各行共享界限，用录入行号可以单独排除。至少保留三个不同的有效处理量。`quality=bad` 需附理由；命令行排除、坏步和窗外原因可同时保留。
- `fit.rows` 对应原始 CSV 行号。报告记载输入字节的 SHA-256、模型、坐标、方法、特征值占比、质心、方向、拟合线段端点和每个输入向量。轴方向或选段不足以判定时，命令行返回 2 并说明原因。

## 算法及判读边界

对有效向量做中心化，求对称散布矩阵的最大特征向量。将其方向选为指向首点减末点，使极性对应逐步消失的分量。三个特征值按从大到小排列，MAD = atan(sqrt((λ₂ + λ₃)/λ₁))。DANG 是定向主轴与原点指向质心的夹角。程序对选段分别多取或少取首尾相邻的一个处理量，记录方向夹角和重新拟合的结果。

若最大两个特征值相对差小于等于 1e-10，方向不唯一。首末差在主轴上的投影小于等于最大中心化分量的 1e-12 时极性不确定。近零质心将 DANG 记为 null，铅直主轴将 D 记为 null。等比缩放检验覆盖 1e-100 至 1e100。MAD 描述点群的几何线性。获得原生分量的地质判断仍依赖岩性、实验顺序和操作者的解释。

## 需求与参照

2026-12-02 通过公开网页逐项读取。航次方法、软件行为和下列源数据属于观察。窄范围的命令行报告可以简化人工核窗交接，是本项目的工作假设。

| 参照 | 观察 | 本项目对照 |
| --- | --- | --- |
| [IODP 399 航次方法 §9](https://publications.iodp.org/proceedings/399/102/399_102.html) | 科学组在离散标本上选退磁首末点、画正交向量图并报告方向、MAD 和角度参数。取芯时方位信息也可能缺失。 | 使用同标本坐标输出，逐行列出选段；暂限自由直线，与航次软件全流程有范围差异。 |
| [PmagPy Demag GUI](https://pmagpy.github.io/PmagPy-docs/programs/demag_gui.html) | 支持人工改动界限，用质量标记排除不良测量，还能画平面并导出 MagIC 表。 | 窗口、排除理由与邻窗差异保存在同一 JSON；输入为平面 CSV，输出为报告。 |
| [Kirschvink 1980，校正版 §4.2](https://web.gps.caltech.edu/~jkirschvink/pdfs/leastsquares_TypoFixed.pdf) | 自由线以质心作原点，λ 的相对大小给出线性指标 MAD。 | 保留特征值占比，以独立 SVD 核对拟合；只实现单标本自由线。 |
| [APSG paleomag API](https://apsg.readthedocs.io/en/stable/api/paleomag/) | 自由线沿首步减末步取向，也有锚定、面拟合与跨标本平均。 | 复现线的定向约定，退化时给出明确诊断。 |
| [Essentials of Paleomagnetism，第九章](https://pmagpy.github.io/Essentials-JupyterBook/chapter9/) | 描述质心射线与最佳拟合线间的 DANG，也解释水平及垂直投影的符号。 | 同比例绘制 N/West 和 N/Up 两个投影。 |

仓库中的时序趋势与测站观测审计处理标量序列或缺测。这里用三个坐标分量联合确定被移除的磁化方向。最大的未知是早期次生分量是否应纳入，故保留人工窗口并报告邻窗敏感性。

## 数据、依赖与复核

PmagPy 的 [zeq 标本示例](https://raw.githubusercontent.com/PmagPy/PmagPy/master/data_files/zeq/zeq_example.dat) 提供 eba24a 的 13 组原始数值。原始表未给出向量量纲，本工具保留源单位和分量比。数据目录保存处理量、模、D、I 四列；转换程序只做球坐标到三维分量变换。PmagPy 项目采用 [BSD-3-Clause](examples/PmagPy-LICENSE.txt)，参见 [Tauxe 等，2016](https://doi.org/10.1002/2016GC006307)。NumPy 采用 BSD-3-Clause，Matplotlib 采用基于 PSF 许可的 Matplotlib License；本工具使用其安装包。示例合成测试与本项目代码分别独立编写。

```bash
python -B checks/convert.py > rebuilt.csv
python -B checks/reference.py
python -B checks/verify.py
```

独立 SVD 直接从源方向和强度求解。它与生产路径的散布矩阵特征分解分别执行。四组基准窗口、解析样本、缺陷处理的实测见 [阶段记录](STAGES.md)。

[独立审查、修正与 V3 复验](reviews/README.md)
