# 脉冲归相 · Pulse Fold

台站实习观测员可以把一段已知脉冲星的总强度记录折叠到自转相位上，检查它在何种色散量（DM）、哪些频段和哪段时间里重现。以下是 2017 年 9 月 20 日 Dwingeloo 射电望远镜观测 B0329+54 的完整 185.69 秒。四列共用同一组频道、保留区间、离脉窗、纵轴与色标。

![同一段射电记录在四个 DM 下的轮廓、频率与时间折叠图](evidence/full/diagnostic.png)

在目录 DM 26.8644275665 pc cm⁻³ 处，前后半段的主峰都落在第 77/128 箱（从 0 编号）。最低频的六个子带各自也在该箱达到最大值。最高频两个子带的最大值分别落在第 94 和 57 箱，单独观察它们时无法作出同样判断。

## 立即复算

Python 3.11 或以上，依赖 NumPy 与 Matplotlib。实测环境为 Linux、Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。图像通过无界面的 Agg 后端生成。进入本目录后运行以下命令。

```sh
python -m pip install -r requirements.txt
python demo.py --out run-excerpt
```

离线演示使用未经改写的原始文件头及首 16,384 帧（7.670 秒），解包前后通过 SHA-256 核对。输出内的 `diagnostic.png` 可直接打开；包内也有已生成的[短片段图](evidence/excerpt/diagnostic.png)和[短片段报告](evidence/excerpt/report.json)。使用空目录或新目录作为 `--out`，已有结果会被保留。

## 逐子带核对脉冲形状

下面把第一半和第二半的脉冲轮廓分开，并为每条曲线保留相同强度尺度。右侧每个点用另一半的其余子带作模板，固定物理相位，一次也不平移曲线。模板排除了所检子带，避免窄带异常自己与自己匹配。曲线按各自中位数扣底，仅用于展示；相关系数以原相位强度计算。

![每个子带两半段的轮廓及独立模板的相关系数](evidence/full/band-agreement.png)

完整记录中，406.5–428.3 MHz 五个子带的两半相关均在 0.945–0.987 左右。428.4–432.7 MHz 降至 0.774 和 0.897，再高的两个子带落在 −0.155 至 0.094。432.8–437.0 MHz 所有 32 个频道都通过质量掩膜，仍缺乏相同的脉冲形状。这些观测支持分别核查信号可见性与频道波动阈值；低相关本身不足以判定干扰来源。

## 从原台站复算完整观测

```sh
python camras.py fetch observation
python pulsefold.py observation/B0329+54.fil --period .714468290759 \
  --dms 0,20,26.8644275665,34 --focus 26.8644275665 \
  --off .05,.40 --out run-full
python compare_archive.py run-full observation/B0329+54.npy
python validate.py --real observation/B0329+54.fil --full-results run-full --out run-checks
```

下载器取得原始文件、台站归档和独立文本头，共约 223 MB。逐个核查散列后落盘，重跑时复用已通过核验的文件。若本地有同名损坏文件，先将它移走再重试。用 `python camras.py excerpt observation/B0329+54.fil copy.fil.xz` 可生成同一离线样例。来源、精确取样范围和完整散列均在[来源清单](examples/source.json)。

常量或非有限归档、原始折叠的常量半段及相位空洞都会使归档相关性无定义。对照命令返回具体原因与退出码 2，并保留已有的合法 JSON 和 CSV。

## 用自己的文件

`python pulsefold.py --help` 列出参数。输入为小端 SIGPROC filterbank、单 IF、8 或 16 位整数、等间隔频轴。支持正负频率步长和显式 signed 字段。提供此次观测对应的**地面视周期**（秒）和至少一个非负 DM。相位零点为参考最高频频道的第一帧时刻。

- 用 `--bad 0,3-5` 按原文件从零编号屏蔽频道。`--rms-cut 8` 逐块遍历全文件，合并每个频道的均值与离均差平方和，并以总体标准差标定强度，排除标准差为零或超过剩余各频道标准差中位数 8 倍的频道。传 0 可关闭倍数阈值。所有试值共用该次标定。标定访问每一帧，避免窄脉冲与固定抽样步长同步而使正常频道看似恒定。
- `--off .05,.40` 用相位箱中心选取左闭右开离脉窗。起点大于终点时跨越相位零点。包内观测的离脉窗是在 V0 检视真实峰的位置后选定，对 V1 所有试值与两半段冻结。
- `--bins 128 --bands 8 --subs 8 --chunk 8192` 设置相位分辨率、物理低到高的子带数、子积分数和每次读取的参考帧数。位移大于分块时逐道读取所需区间。
- 原数据损坏、未知 SIGPROC 字段、多个 IF、非地面视文件和不适配的参数会报告错误。裁切文件时保留完整频谱帧，同时使显式 `nsamples` 与有效帧数相符。

## 折叠、权重与导出

每道使用 `delay_s = 4148.808 × DM × (1/f_MHz² − 1/f_high_MHz²)`。把位移四舍五入到采样帧 k 后，用该道原始帧 t+k 为参考帧 t 累加标准化强度。对于频道 c，所有 DM 只比较 `0 ≤ t < N − max_DM(k_c)`，文件两端没有可借用的数据。不同频道允许拥有不同长度的有效区间。相位箱取 `floor(frac(t × tsamp / P) × bins)`。仅在最终展示时按各箱真实采样数求均值。

| 输出 | 读法 |
|---|---|
| [diagnostic.png](evidence/full/diagnostic.png) | 每列一个 DM，上为折叠轮廓，中为频率–相位，下为时间–相位。绿底标示冻结的离脉窗。热图各行减去该行离脉均值，色标在所有列间共享。 |
| [profile.csv](evidence/full/profile.csv) | 每个 DM 与相位箱的归一化平均值、样本计数及离脉标志。零计数箱的均值留空。 |
| [channels.csv](evidence/full/channels.csv) | 原频道、物理频率、子带、标定均值和标准差、排除原因、每道有效长度及各 DM 的位移。 |
| [folds.npz](evidence/full/folds.npz) | `band_half_sum/count` 保留 DM × 半段 × 子带 × 相位联合计量。`band_sum/count`、`time_sum/count`、`half_sum/count` 三维数组，第一维是 DM，末维是相位。包含频率数组、布尔掩膜、未量化延迟和整数位移。标记为坏道的位置在 `end` 数组内无意义，以掩膜为准。 |
| [report.json](evidence/full/report.json) | 实际头、参数、单位、保留频道、有效计数及离脉指标。该指标为窗外最高箱减离脉平均值，再除以离脉各箱之间的样本标准差。分母低至数值舍入量级时指标留空。 |
| [band-agreement.csv](evidence/full/band-agreement.csv) | 所选 DM 的各子带在前后半段分别与「另一半中所有其余子带」进行零相移 Pearson 对照。含有效样本、可比较相位箱和频道数；相位缺失或方差为零时相关栏留空。 |
| [archive-profiles.csv](evidence/full/archive-profiles.csv) | 全程、两半段轮廓及官方归档对齐前后的轮廓，可独立重算形状相关性。 |

## 实测结果与边界

待检问题是，使用台站给定的 DM 后，低频延迟可否得到校正，已知周期的窄峰能否在不同时间段重现。均匀无脉冲噪声、错误 DM、升降频轴以及独立归档分别检验不同的失败情形。

| DM (pc cm⁻³) | 峰箱 | 前半 / 后半峰箱 | 峰高 / 离脉标准差 | 计入样本 |
|---:|---:|---:|---:|---:|
| 0 | 91 | 90 / 91 | 34.82 | 86,446,650 |
| 20 | 80 | 80 / 80 | 124.42 | 86,446,650 |
| 26.8644275665 | 77 | 77 / 77 | 189.89 | 86,446,650 |
| 34 | 73 | 73 / 73 | 103.18 | 86,446,650 |

256 道从 441.400 至 406.53671875 MHz，采样间隔 468.1142857 μs。在目录 DM 下两端延迟 0.102322 s（218.58 帧）。218 道通过全程标定。官方归档原形状为 19×1×256×1024，按积分和频道平均后每八箱合一。在整段轮廓上只拟合一次循环相位偏移（61 箱），完整记录与归档的 Pearson r 为 0.9558。固定该偏移，两半段分别为 0.9542 与 0.9536；两半段相互为 0.9920。[归档对照数值](evidence/full/archive-comparison.json)

`python validate.py --out run-checks-offline` 可不下载数据运行注入、格式、边界及 24 组独立白噪声对照。注入 DM=5 的窄峰落在所设第 18 箱。逐采样标量参照与分块累计误差小于 3×10⁻¹³，计数相同。真实记录反排所有频道并改变分块大小，所有权重逐项相等，累计和最大差为 2.92×10⁻¹¹。24 个噪声种子在全部四个试值共 96 次计量，峰高 / 离脉标准差范围为 1.03–4.34。[回归明细](evidence/checks/validation.json) · [全部噪声试值](evidence/checks/noise-controls.csv)

评审反例可用 `python review_regression.py --out review-check.json` 重算。将 16 帧周期的窄脉冲遍历全部 16 个起点，测试分别检验七道周期信号、一个噪声频道和一个真正恒定频道。另有双峰轮廓跨半段偏移、子带排除和不完整相位箱的对照，以及前次有效档案在五类失败后的逐字节核验。[回归记录](evidence/checks/review-regression.json) · [旧标定与新标定的实际观测比较](evidence/checks/v1-v3.json)

噪声对照使用 24 道、8192 帧及 64 箱，用于检查算法是否系统地产生尖峰。真实记录存在频带不均和干扰，白噪声分布不能校准真实观测的假阳性率。目录 DM 在此四点网格中最高，单个源的一次观测无法约束 DM 的不确定度。固定地面视周期适用于短时已检波观测，未实现光行时、长时星历、多普勒漂移、相干电压消色散或绝对通量标定。归档比较在全部数据上估计相位偏移，因此是形状复核。

## 参照实现

| 参照 | 可比较的能力 | 本项目的边界 |
|---|---|---|
| [SIGPROC](https://sigproc.sourceforge.net/) | 读取 filterbank，按 DM 消色散，按已知周期折叠。 | 只处理单 IF 与均匀频轴子集，逐道披露同窗比较使用的采样数。本次以标量参照和台站归档核验，未运行 SIGPROC 二进制交叉测试。 |
| [DSPSR](https://dspsr.readthedocs.io/en/latest/manuals/dspsr.html) | 以固定周期或星历折叠，生成保留子积分的脉冲星档案。 | 支持固定地面视周期，用 PNG、CSV、NPZ 供教学复核。长时星历与 PSRFITS 输出仍需完整工具链。 |
| [PulsarX](https://arxiv.org/abs/2309.02544) | 对候选处理 RFI、消色散与折叠，并用多个分面检验结果。 | 面向已有周期和候选 DM 的检查，实现显式频道掩膜与透明阈值，需要人工解释窄带残留。 |

## 署名与阶段记录

原始观测与独立归档由 Dwingeloo Radio Telescope / [CAMRAS](https://www.camras.nl/) 发布，观测者 **CB+TJD**，2017-09-20 07:05 UTC，源 B0329+54。源站要求重用时注明观测者、机构与数据页。样例只做无损压缩和前缀截取，诊断图、计量与归档的相位重采样为本项目派生。随附原文本头中的 Telescope=Effelsberg、Datataking Machine=FAKE 是格式标记，活动站点归属依据发布目录。数据授权为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[数据目录](https://data.camras.nl/pulsars/) · [源站指定的目录链接](https://charon.camras.nl/public/pulsars/) · [归档数组说明](https://data.camras.nl/pulsars/formats.html)

项目负责人为本批 P07 的 Codex 代理，实际完成数据取得、程序、运行与报告。观测者是源数据贡献者，未参与本代码实现。批次主代理负责登记和独立评审调度，独立实务评审者为本批 bench 代理，复现并提交了固定步长混叠与常量归档两个反例。各轮实作、检验及遗留问题见[阶段记录](STAGES.md)。
