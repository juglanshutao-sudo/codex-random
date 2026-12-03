# P02 独立评审 · 问题、文献与可证伪性

评审者 /root/literature，2026-12-02，批次 20261202-2c70a828。冻结提交 `2108ff8349083486e9cf0bc84095e2dcd0e10019`。从私有对象库直接按该项目的树和 blob 提取文件，在 Linux x86_64 6.18.64、CPython 3.12.14 上测试。工作目录为 `/tmp/umber-p02-literature-v1/axis-noise--2c70a828--p02`。本评审没有参加研发，未使用 Dot。

**V1 判定**　两个登记种子的八个高噪声分层均支持登记的有限模拟假设。独立追加种子产生了可重放的驳回。研究问题、数值对照及默认仿真结论成立。自定义零斜率研究可因一项总体参照无有限解而丢失整批结果，须修复并独立复验。

## 参照核对

2026-12-02 打开三份原始文档。NIST 对同一对象的成对测量、双轴独立误差、外部提供误差比或从重复测量估计的描述与本题相符。R 包的 xstd、ystd 可逐观察变化，且 id 可指定分组 jackknife。V1 明定恒方差及相互独立误差，外部文档中逐点标准差与分组推断的能力超出了本作实现。[NIST Dataplot](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/demfit.htm) · [R deming](https://search.r-project.org/CRAN/refmans/deming/html/deming.html)

独立从 NCSS 手册第 2 页录入十组 X/Y，从第 13 页读取模型。NCSS 给出的误差方差 X=0.032、Y=0.008，误差比的方向与本项目互为倒数。CLI 执行 `python3 -B axis_noise.py fit /tmp/umber-p02-literature-v1/ncss.csv --ratio .25` 得到斜率 `1.0011942278194905`、截距 `-0.08974489900704263`。两者与原书高精度系数的绝对差均小于 1e−12。这个算例核对了实现与单位约定。两组建模参数 (潜在方差、斜率、X 误差方差、Y 误差方差) 分别取 (1,1.5,1,1) 和 (1.25,1.2,.75,1.45)，实际代入均给出观测矩 (2,1.5,3.25)。潜在方差未知时，仅凭这样一份联合正态成对数据无法辨识两种斜率。仿真生成器的潜在方差已知为 1，读者使用外部数据时须另有测量精度依据。[NCSS 手册例 1](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Deming_Regression.pdf#page=13)

## 重新生成、独立计算和对抗性换种子

在上述私有副本运行下列命令。默认导出的五份文件逐字节相同，包括压缩明细。六项现有测试均通过。`check.py` 从导出的每一层样本矩独立以白化后的主轴角度重算斜率，没有调用项目拟合函数。

```sh
p=/tmp/umber-p02-literature-v1
python3 -B axis_noise.py study --out "$p/independent"
diff -qr evidence/registered "$p/independent"
python3 -B -m unittest discover -s tests -v
python3 -B "$p/check.py"
```

共 5,760 组样本。对高噪声的 1,920 组逐次独立计算，两个种子按 n=24、160 及 β=−1.5、+1.5 排序的 ΔMAE 如下。每格 240 次，负值表示真比 Deming 的平均绝对误差较低。

|种子|24 / −1.5|24 / +1.5|160 / −1.5|160 / +1.5|
|---|---:|---:|---:|---:|
|340927|−0.3976709|−0.3870854|−0.7348796|−0.7259962|
|954131|−0.4671098|−0.4315667|−0.7215726|−0.7258338|

额外挑战按 1、2、… 依次搜索，选择首个在 n=24、β=+1.5 条件失败的种子 8；随后用正式 CLI 复算完整设计。以 `design.json` 为基础将 `seeds` 设为 `[8]`，保持所有其他值，执行 `python3 -B axis_noise.py study --design /tmp/umber-p02-literature-v1/seed-8.json --out /tmp/umber-p02-literature-v1/run-seed-8`。四层结果依次是 **+5.38420、+0.94150、−0.71823、−0.74154**，报告输出「驳回」。小样本正斜率组 219/240 次仍更接近真值；重复 82 的绝对误差增量约 334.73。这项搜索只能证明存在反例，不能估计不同种子间的失败频率。每个种子使用同一潜在随机数比较多个条件，不能视八层为八次独立验证。此前登记的两个种子各自支持，结论只限指定噪声、样本量、误差损失及有限随机重复。共享版本中协议与报告首次共同出现在冻结提交，因此本评审能核对预设内容，无法独立验证登记早于模拟的时间顺序。

## 自定义研究阻断

`study.py:136` 计算若干模型的总体斜率时，任一理论最优线为竖直就抛错。复现用下列配置和命令。输出为 `axis-noise: optimal line is vertical; no finite slope`，退出码 2，目的目录未发布，四组已生成的样本和其他可用理论值皆不可读取。

```json
{"seeds":[9],"sample_sizes":[8],"slopes":[0],"sigma_x":[1.15],"sigma_y":[0.65],"ratio_factors":[0.25,1,4],"repeats":4}
```

```sh
python3 -B axis_noise.py study --design /tmp/umber-p02-literature-v1/zero.json --out /tmp/umber-p02-literature-v1/zero-out
```

建议逐项给理论参照标出竖直/方向不可辨识的状态，保留每项已定义的有限模拟度量。修复要重新检查上述配置、默认八层及 seed 8 的驳回结果。工程问题没有改变冻结版已经保存的默认数值。

独立临时证据位于 `/tmp/umber-p02-literature-v1/` 的 `check.py`、`check.txt`、`ncss.csv`、`extra.py`、`extra.txt`、`run-seed-8/report.md` 和 `zero.json`。长期复核可从项目自带的 `design.json` 修改本文列出的字段，原始登记数据见 `evidence/registered/`。
