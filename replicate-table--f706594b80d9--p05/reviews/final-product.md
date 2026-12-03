# P05 独立产品终验

结论为**接受**。2026-12-03 UTC，由初审同一独立评审人 data_review 在 create_batch / 20261202-f706594b80d9 执行。Linux 6.18.64，Python 3.12.14。V1 记录见 [初审](product.md)。本次从统一冻结提交 `06913d1cc43da35828d44ce2e0a2ff973739f9a0` 用 `git archive 提交:项目目录` 提取临时副本，核对项目树 `dca2a06d2187b2307e3a88402d5608629ec6cd64` 后运行。

### P05-1 复验

用 V1 评审保留的单人 WY 文件（PWGTP 文本为 `1_0`），再次运行 `python replicate_table.py bad-weight.csv --definition wy-full.json`。V1 把该输入计为 10；本版退出 2、标准输出 0 字节，指出 CSV 第 2 行、PWGTP 和错误文本。原问题已关闭。

### V3 重叠人群比例差

执行 `python replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_contrasts.json --out audit`，另用 Census 2023 原始 csv_pdc.zip 经正常 CLI 执行同一分析，stdout 的 contrasts 报表与 audit/contrasts.csv 逐字节一致。重开 contrasts.csv 和 contrast_replicates.csv，共 2 条对照和 162 条逐权重记录。

另写临时程序从原始 ZIP 按 18 岁以上、25–44 岁、35–64 岁逐人累加 81 组女性分子与总分母，使用 fractions.Fraction 从每对分数求差，再以 4/80 计算方差。25–44 岁组减全体成年人，点差 −0.9599969504187429 个百分点，SE 0.17325303132217762，MOE 0.28500123652498216；25–44 减 35–64 岁，点差 1.6338604133901748，SE 0.202696423283952，MOE 0.333435616302101。两项输出 SE 的绝对误差均低于 1e−13。

初次终验运行 `python -B -m unittest discover -s tests -v`，日志记录 17 项测试全部通过（3.014 秒）。初稿将数量误录为 15。重新从上述冻结项目树提取副本，执行 `python -m unittest discover -s tests -q`，再次得到 17 项通过（2.918 秒，退出码 0）。

**终验接受。** 指标与同一份微观样本的配对副本一致，能够复算两个重叠域的差异。零分母及需 GVF 的情形仍按文档标示。[Census PUMS 原始 ZIP](https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_pdc.zip)
