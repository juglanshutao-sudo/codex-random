# P02 方法与实现独立评审 · V1

评审者 method，批次 20261202-2c70a828，Dot 未介入。冻结提交 `2108ff8349083486e9cf0bc84095e2dcd0e10019`。在独立临时目录逐文件校对 Git blob SHA-1 后复算。环境为 CPython 3.12.14，Linux 6.18.64 x86_64。以下命令均在冻结项目的副本中运行。

## 影响可配置研究的缺陷

`study.py` 第 129–137 行将每组的总体目标强制转换为有限斜率。它与有限随机样本的拟合是否成功是两个问题。一旦某一方法的总体方向竖直或不唯一，该整个研究的仿真估计、其他对照与报告均被丢弃。

下列 JSON 是完整输入。运行 `python3 axis_noise.py study --design zero.json --out zero-run`，退出码为 2，输出 `axis-noise: optimal line is vertical; no finite slope`。

```json
{"seeds":[7],"sample_sizes":[8],"slopes":[0],"sigma_x":[3],"sigma_y":[1],"ratio_factors":[0.25,1,4],"repeats":3}
```

总体矩为 (A,C,B)=(10,0,1)，错设的 λ 为 1/36，白化后的主轴竖直。真比与 OLS 的总体目标均为 0。将 sigma_x 改成 [1]、ratio_factors 改成 [0.5,1] 后再次实跑，退出码仍为 2，输出 `axis-noise: slope unidentified: all directions minimize loss`。建议 V2 将两种退化的总体方向记录在对应方法行，用空值或明确状态表示无有限/唯一目标，保留样本估计与其他比较，并在两种输入上验证输出内容。

## 独立复算

- `python3 -m unittest discover -s tests -v` 输出 `Ran 6 tests ... OK`。`python3 axis_noise.py study --out ../reproduction` 后执行 `diff -qr ../reproduction evidence/registered` 退出 0，5 类输出文件逐字节一致。以 README 中的重放命令输出种子 340927、第 2 次、24 对观测的 CSV，`cmp` 已存反例的退出码为 0。
- 从 NCSS 例 1 第 14 页的十对原始读数重新制作 CSV，再执行 `python3 axis_noise.py fit ../ncss.csv --ratio .25`。结果为 OLS 斜率 0.8616233847697904、Deming 斜率 1.0011942278194905、截距 −0.08974489900704263，与该手册第 13 页全精度结果分别相差小于 2e−15。NCSS 公布的是相反方向的方差比 4。该公开算例验证估计器与输入接口，本研究的效果比较仍完全来自仿真。[NCSS Deming Regression 例 1](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Deming_Regression.pdf#page=14)
- 用标准库 csv 和 gzip 打开 `evidence/registered/trials.csv.gz`，独立按 SHA-256 前八字节重算全部试验种子。在 960 个 (seed,n,trial) 区块中，每块恰有 6 个不同的 (β,sx,sy) 条件。以每个数据行共用的 A、B、C 验证三个 Deming 解的协方差符号，以及 Cb²+(λA−B)b−λC 的残差。以各项绝对值和归一，实测 `max relative polynomial residual 4.574798071655612e-16 roots verified 17280`。基于同一行的 OLS 和真比绝对误差重算配对差，24 组均与汇总一致（相对容差 1e−14）。不同方法获得相同观测，又共享相同的潜在斜率评分基准。跨噪声与正负斜率的分层使用共同随机数，因此八个分层结果不宜当作八份完全独立证据。
- 预定高噪声的八个分层（两个独立主种子，各自四层）均获负的配对 MAE 差。发现种子的小样本、正斜率组，MAE 差约 −0.38709，但真比 RMSE 约 0.954，高于 OLS 的 0.869。有限重复的表现同时依赖损失函数、样本量与噪声比。种子重放的低噪声单样本也确实对 OLS 更有利。

## 参照与结论边界

V1 的计算和配对比较支持协议规定的有限样本判决。仪器误差独立、正态、同方差，真比来自生成器，对可识别性的论述与此一致。外部算例只支持给定比值时的拟合系数，无法验证真实设备中的准确度或重复测量估比。V1 工程缺陷影响用户修改斜率和噪声的研究入口。待 V2 修复后须用两个边界配置重验。
