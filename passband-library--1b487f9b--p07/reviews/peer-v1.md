# 光谱过带台 V1 独立审查

审查者为本批 P09 负责人，未参与 P07 开发。审查对象为 `27775b2c78f13b996ef29573fe14657c4138c1e5`。用 `git ls-tree -r` 获取该项目 17 个 blob 的 Git 对象编号，对现行源文件逐个计算 SHA-1 并全部吻合。在独立临时目录复制项目，所有输出均写入临时目录。环境为 Python 3.12、Spectral Python 0.26、NumPy 2.3.5、SciPy 1.17.0。

## 需要修正的边界

**两个物理通带仅在端点接触时，CLI 可能返回一个表面有效的实测值。** 用单通道类型 5 的 ENVI 库，中心 400 nm、FWHM 1.2 nm、值 0.73，目标 CSV 为 `edge,401.2,1.2,nm`。执行 `python passband.py edge.hdr t.csv`。数学交集只有 400.6 nm，其积分为零。实际输出为 `partial`、值 0.73、权重 1、长度覆盖 4.7369515717340014e-14；返回区间为 [400.59999999999997, 400.6]。这会将本不应外推的位置变成一个可被下游消费者直接采用的数值。根因位于 `overlaps` 端点的直接比较。

**同族误差也会将连续覆盖写成缺口。** 使用中心 400 与 401.3 nm、各宽 1.3 nm，目标 400.65 nm、宽 2.6 nm。两源带覆盖整个目标。执行 `evaluate` 后得到 `partial`，长度覆盖 0.999999999999965，分别记录 [399.35, 400.65] 与 [400.65000000000003, 401.95]。请统一交集、并集和状态对等端点的解释，并保留真实可分辨的窄交叠与窄缺口，用普通十进制数和 µm/nm 两种等价输入各测一次。应避免用宽松的固定相对阈值吞掉有意义的数据。

## 正常路径与交叉依据

- 在临时工作副本执行 `python -m unittest discover -s tests -v`，6/6 通过。用 `spectral.io.envi.open('examples/teaching.hdr','examples/teaching.sli')` 重新打开原始 ENVI 二进制。两行依次为 [180,210,360,510,600,650] 和 [480,420,-9999,300,300,265]，说明此原创例子的非零偏移及大端头可由独立读者解释。
- 执行 `python examples/import_relab.py measurement.tab relab`，再以 `python passband.py relab/relab.hdr examples/targets.csv --source-bands relab/assumed-widths.csv` 生成结果。原始资料是本批已获取的 PDS RELAB c01ag0 表，SHA-256 为 `23801ddeea1ce48fe72e8fda48cb13dc79ccc384f7d0a2ff8c18f14e242ac326`。审查者自己按文本行和空白拆列并配对，在 SPy 重开 relab.hdr/sli 后与 226 个波长和值逐一比对，全部相等。没有使用作者生成的 JSON 当作数值真值。 [PDS 原始表](https://pds-geosciences.wustl.edu/speclib/urn-nasa-pds-relab/data_reflectance/bdr2/c01ag0.tab)
- 以 SPy 的 BandResampler 重算四个真实数据输出，又用 SciPy quad 对每个正长度交集独立积分。指数核使用 exp(−4 ln(2) ((λ−c)/w)²)，每源带观测用其交叠积分加权。源宽均取明确的 10 nm 假设。三者得到下表。

| 目标中心 / nm | 工具 | SPy | 独立数值积分 |
|---|---:|---:|---:|
| 495 | 0.895335 | 0.895335 | 0.895335 |
| 515 | 0.896835 | 0.896835 | 0.8968349999999999 |
| 520 | 0.89755 | 0.89755 | 0.89755 |
| 750 | 0.9029453646882135 | 0.9029453646882134 | 0.9029453646882134 |

建议 V3 用一组可核验的非高斯目标响应或不同宽度情景，展示真实输出对模型假设的敏感度。当前核查支持既有高斯模型内的数值表现，未实测仪器响应或商业 ENVI 程序。V1 待上述端点修正后复验。
