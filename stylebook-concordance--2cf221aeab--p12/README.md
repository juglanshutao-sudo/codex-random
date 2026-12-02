# Stylebook Concordance

档案抄录可以同时保存原件上的日期和可比较的公历日期。比如英格兰年首为 3 月 25 日时，写作 1731/32 年 2 月 11 日的日期在一月起年的儒略历上为 1732-02-11，公历上为 1732-02-22。此命令行程序保留这三层解释，支持整册校核。

## 先试一条

需要 Python 3.8+，使用标准库。在本目录运行：

```sh
python3 concordance.py interpret '1731/32-02-11' --profile england --year-style civil --source 'Feb. 11 1731/32 O.S.'
python3 concordance.py interpret '1699-02-02..1699-02-04' --profile julian --year-style unknown
python3 concordance.py day 2361222
python3 concordance.py audit examples/ledger.csv > audit.jsonl
./verify.sh
```

第一条输出 day_number 2353712。第二条输出两个离散的三天区间，一种解释将原年的 2 月放在现代纪年的次年。第三条输出英格兰 1752-09-14，可对照前一日 2361221 的英格兰标签 1752-09-02。

## 准备转录

每行输入五列（表头见 [样本](examples/ledger.csv)）。record 是馆藏定位符，source 是原样题记，expression 是人工录入的解析式，profile 选择当地日历规则，year_style 选择原件的年首解释。带空格、逗号、引号或换行的 source 可用标准 CSV 引号保存。工具不推测地名、读手写体或自动补齐模糊字迹。

- 输入 `YYYY-MM-DD`、`YYYY/Y-MM-DD`、`YYYY/YY-MM-DD` 或全写次年，双年份左侧为 Lady Day 年、右侧为相邻的一月年。录入范围为 1500–2099。用 `..` 连接首尾两日得到闭区间。
- profile 选 `julian`、`gregorian`（两者均按所选历法外推）或 `england`（1752-09-02 之后为 09-14）。England 不覆盖苏格兰或其他改革地区。
- year_style 选 `jan1`、`lady-day`、`civil` 或 `unknown`。lady-day 明确按 3 月 25 日换年。civil 应用于英格兰法定年首，包括 1751 年结于十二月底的短年。unknown 保留抄写者可能采用的两种固定年首；同一对区间端点使用同一个解释。已知跨年首改革的文书应选 civil。明确写出的双年份过滤与之不相容的解释。
- 输出中的 first、last 提供日序、现代年号儒略日期、公历日期及所选年首。inclusive_days 计算真实经历的自然日。多个解释落在同一日期时共用一个区间，interpretations 列出适用的全部假设。从 JDN 逆推的三个标签总采用一月起年的号码。整数 JDN 对应该日正午的儒略日编号。
- 审核输出按行生成 UTF-8 JSONL。格式正确但内容无效的记录标有 invalid、输入与 CSV 结束行，并继续下一条。退出码 0 代表全部可解释，1 代表有坏行，2 代表命令、文件结构、流或字符编码有误。2 可能伴有已读行的部分输出。更多字段样例见 [实际运行结果](evidence/example.jsonl)。

## 依据与边界

[立项依据及三项参照](DESIGN.md)链接至 TEI 的 calendar/when 定义、USNO 的历日转换说明及 FamilySearch 的双年份教学示例与需求讨论。原文与规范值分离遵循 TEI 思路，固定历法映射与标准日期相对照。暂不提供 GEDCOM 或 TEI 完整文档的解析，不涉及其他地区、时间或时区。示例表为本项目编写的教学数据。实现为原创 Python。验证与改进经过见 [阶段记录](STAGES.md)。

## 把两份题记放在同一条日轴上

同一件事的多种读法使用同一 record 键，运行 `python3 concordance.py collate examples/readings.csv`。每行结果保存该事件的全部题记、CSV 行号、采用或排除的解释，以及各行共同允许的一个或多个公历区间。这样可比较儒略历原件和按公历编排的索引。compatible 只说明历法上有共同日期；single 是单独一条读法，conflict 表示交集为空，invalid 表示输入有误而无法判断。日期未知时的两个候选区间之间可以有很长的空白，程序不会将其填上。

[样本出处](examples/SOURCES.md)区分家族圣经转引、藏品机构释读、法令摘录和教学数据。gw-birth 的两个写法均包含 1732-02-22；folio-test 有意展示一个互相排斥的例子，因此样例命令返回 1。详见[实跑逐事件结果](evidence/readings.jsonl)。分组按 record 原值精确匹配并保留出现顺序，数据集须能装入内存。多个文书恰好指向同一天，仍需人工核对是否属于同一件事。
