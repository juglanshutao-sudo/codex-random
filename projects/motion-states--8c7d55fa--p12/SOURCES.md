# 使用情境、参照与数据权利

实读日期为 2026-12-01。以下资料分别用于确定值班任务、定义统计目标和准备可重复的现场数据。原文、图表和作者代码均未复制。

| 阅读对象 | 读到的具体做法 | 本项目采用与保留的差距 |
| --- | --- | --- |
| [ifm · Monitoring of compressor operation](https://www.ifm.com/us/en/shared/successstories/usecases/moneo/uc21-moneo-energy-consumption---compressor)，见安装与 operating ranges | 厂商案例用电流传感器、采集转换器和 moneo 区分停机、空载、带载，按状态累计时间，给出了特定设备的电流阈值 | 设计单通道班次审核、持续时间汇总和日志交叉确认。使用模拟压缩机电流，未接入该设备或采用其阈值。没有验证预测性维护或节能收益 |
| [Industrial Compressed Air System Optimization](https://doi.org/10.3390/pr13113590)，§3、图 5 和图 9 | 作者同步测量功率、压力、流量，比较生产与非生产时段。报道的优化工况夜间待机约 17 kW，开工后上升至 42–54 kW | 支持从持续工况与转换期取证的真实需求。该研究的多仪表是检验物理解释的参照；本工具仅持有单路读数 |
| [hmmlearn 0.3.3 Tutorial](https://hmmlearn.readthedocs.io/en/0.3.3/tutorial.html)，Training、Monitoring convergence、Working with multiple sequences | 多序列需显式保留长度，模型顺序可能交换，多个初始化需比较得分。可选择 MAP 或 Viterbi 解码 | 重启日志、独立序列边界与按均值排序进入实现。外部库验证同参数下的推断。hmmlearn 支持多维发射、更多模型族；这里只承诺一维高斯与人工审核 |
| [Stan Functions Reference 2.40 · Hidden Markov Models](https://mc-stan.org/docs/functions-reference/hidden_markov_models.html)，hmm_marginal 与 hmm_hidden_state_prob | 转移从矩阵行指向下一列；序列边际对数密度对隐路径求和，后验状态概率是给定整段观测和参数的逐时刻边际量 | 报告明确区分序列密度、边缘 MAP、Viterbi 和人工结论。当前拟合为点估计，未纳入后验参数抽样的不确定性 |
| [UCI · Steel Industry Energy Consumption](https://doi.org/10.24432/C52G8C)，变量表、引用及许可 | 韩国光阳钢厂的真实用电量，原表 35,040 行，有日历、无功量及 Load_Type 等字段 | 带日期拆分的 2,016 个等间距点用于现场检验。不把工厂总表当作单台压缩机或真实设备状态，Load_Type 全部排除 |

## 数据改编与来源

Sathishkumar V E、Changsun Shin、Yongyun Cho（2021），*Steel Industry Energy Consumption*，UCI Machine Learning Repository，DOI 10.24432/C52G8C。[数据目录](https://archive.ics.uci.edu/dataset/851/steel+industry+energy+consumption) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

钢厂数据及其改编部分沿用 CC BY 4.0。原作者未参与也未背书本项目。改动为保留日期与 Usage_kWh、选取 2018-01-01 至 2018-01-21、按日期和钟点排序、把钟点转换成每日从零开始的 15 分钟采样号，再拆为前 14 天与后 7 天。源文件每个日期的 00:00 行原位在 23:45 后面，提取程序按源标注日期的钟点重排。整日边界视作独立序列，未跨日连接。该时间解释及冬季三周的范围限制了跨季、跨厂推断。

原 ZIP 的 SHA-256 为 `d82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef`。核对上游时下载 UCI 的 ZIP，在项目目录运行下方命令即可按同一规则重建；日常演示直接读取随附 CSV。每份派生文件的 SHA-256 和运行环境在 [manifest.json](evidence/study/manifest.json)。

```sh
python tools/extract_steel.py steel+industry+energy+consumption.zip
```

压缩机演示与压力测试全部由本项目生成，模拟工况和审核人均为示例。原创程序、说明和模拟数据使用 [MIT](LICENSE)。科学资料的著作权归各原作者。NumPy 使用 BSD-3-Clause，外部验证用的 hmmlearn 使用 BSD-3-Clause，可选绘图用 Matplotlib 使用其 PSF 衍生许可证，这些库均由环境安装。
