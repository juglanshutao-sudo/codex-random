# P05 独立产品评审

评审任务为 create_batch / 20261202-f706594b80d9 的普通产品评审，执行人为 data_review，向 /root 报告。2026-12-03 UTC，Linux 6.18.64，Python 3.12.14。V1 提交 `31a07935b199c90dbfdcc86daf55d48542a9ba42`，项目树 `5ef1863c8b89b67a8f11ebc7b83b7495ec118261`。先使用 `git rev-parse 提交:项目目录` 确认树对象，再从 `git archive 提交:项目目录` 提取独立临时副本，以下观察均来自该版本。

## 实际操作与参照

从项目目录运行 `python replicate_table.py examples/data/dc_person.csv.gz --definition examples/dc_women_by_age.json --out dc-audit`。重开 table.csv，25–44 岁组的分母为 258604，分子为 135782，占 52.50576170515537%，90% 误差为 0.2950848701242387 个百分点。以怀俄明摘录和对应 JSON 重跑，144 条中有 49 条达到 90 岁，加权占比 40.46781401540363%，误差 8.562325593132114 个百分点。结果还保存了可重用的分析定义与逐副本分子、分母。

另用当地缓存的两份 2023 Census 原始 ZIP 通过同一 CLI 根据全州人员重新计算（定义含 title、universe=`True`，DC 的 target 为 `SEX == 2`，WY 为 `AGEP >= 85`）。在原始州表中，DC 6735 行，女性估计 358156/SE 506.8832/MOE 833.8229；WY 6024 行，85 岁以上估计 10517/1025.6141/1687.1352，取整均等于公布表。副本权重中出现的负数应保留；Census 2023 准确度说明第 12–13 页给出相同的人权重规则和全样本中心。两个均为 True 的组谓词使程序退出 2，明确指出 CSV 第 2 行的分组重叠。冻结版的 10 个自动测试通过。普通表格软件可读取导出的单层 CSV；GVF 计算属于文档披露的范围以外。[Census 校验表](https://www2.census.gov/programs-surveys/acs/tech_docs/pums/estimates/pums_estimates_23.csv)

## 发现 P05-1 · 输入校验 · 低

取 `examples/data/wy_age85plus_public_person.csv` 的表头和第一条记录，把 PWGTP 的单元格文本改为 `1_0`，保留其余 80 个副本权重。用上述 WY 定义运行同一入口。实测退出 0，All 行的 base 与 count 均为 10，并发布 count_moe90=127.22455949029654。Census 文件采用十进制整数字段；Python 的 int 也接受下划线，因而手工裁剪或编辑引入的非数字符号会在统计结果中消失。建议按十进制整数的文本语法核对权重和问卷编码，保留真实副本中的负号，对坏字段给出行号和列名。

责任人为 P05 作者，发现人为独立评审 data_review。V1 可以复现两州示例与官方校验值，P05-1 已报协调者，待作者处置并复验。
