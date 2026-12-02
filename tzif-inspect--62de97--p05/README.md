# TZif Inspect · 检查已编译的时区文件

维护运行时或发布时区数据时，可以直接检查部署机器上的 TZif 二进制。输出给出源文件 SHA-256、显式转场的 UTC 秒、最后一个旧墙钟秒、第一个新墙钟秒、两侧时差与时区缩写。这样能定位非整小时回拨、跨日期线跳日，以及同一 UTC 偏移下只换缩写的转场。

## 运行

Python 3.10+，只使用标准库。在本目录运行以下命令。样本含原创 zic 源码及编译后文件，在没有系统时区数据库的机器上也可检查它。

```sh
python tzif.py examples/Example/Harbour --from 2024-01-01T00:00Z --until 2025-01-01T00:00Z
python tzif.py examples/Example/Harbour --json > report.json
python -m unittest -v
```

样本在 2024-04-06 20:15 UTC 向前跳半小时，在 2024-10-05 19:45 UTC 回拨半小时。[完整 JSON 演示](evidence/harbour.json)

```sh
python tzif.py /usr/share/zoneinfo/Australia/Lord_Howe --from 2024-01-01T00:00Z --until 2025-01-01T00:00Z
zdump -v -c 2024,2025 Australia/Lord_Howe
```

起止为半开区间，可用 UTC epoch 整秒或带时区的 ISO 时间。命令成功返回 0；读取失败、无效结构、超出支持范围或参数错误返回 2。标准输出可重定向。设备没有上述 zoneinfo 路径时，请提供自己的文件。若要重编样本，可运行 `zic -d examples examples/harbour.zic`；不同 zic 版本可生成等价但字节不同的文件。

## 解码与判断边界

读取 TZif v1 的 32 位表、v2/v3/v4 的第二个 64 位表。开始前的显式本地时间类型取类型 0。逐转场检查时差有无增加（gap）、减少（fold）或保持（same-clock）。UTC 数字来自文件，JSON 中 UTC 与本地钟面可读串均无尾缀，字段名标识时间基准；超出 1–9999 年时可读串为空，保留有符号整数时间戳和偏移。表示截断范围或未知本地时间的 `-00` 保留原名，不能据此断言真实的历史本地时间。

footer 逐字显示，不作预测，筛选结果为零也可能是给定区间只有 footer 规则。检查签名、计数、表界、索引、缩写终结符、时间顺序和 indicator 关系；不作完整的 POSIX footer 语义验证。拒绝含闰秒表的权威块；`right/` 的非 POSIX 时标不与普通 UTC 秒混用。文件上限 16 MiB。

## 需求与参照

2026-12-01 查阅的一手文档说明三项已有工作流。需求推断是部署维护者需要在没有源规则文件时定位边界差异；未开展用户访谈。

- RFC 9636 的头、数据块、尾部及附录 A 记录不同版本和未来规则的互操作陷阱。以显式表/尾部分栏呈现，优先准确定位已存字节。[RFC 9636](https://www.rfc-editor.org/rfc/rfc9636.html)
- IANA tz 的 zdump 可导出指定年份的边界两侧。与系统 zdump 的 Lord Howe 结果逐时核对，额外提供文件摘要和可机器读取的两侧类型。[手册](https://github.com/eggert/tz/blob/main/zdump.8) · [实际对照](evidence/zdump-lord-howe.txt) · [本工具输出](evidence/lord-howe.txt)
- Python zoneinfo 支持从文件载入规则及 fold 语义。测试独立载入文件，从 UTC 两侧转为当地时间再逐项比较。本工具聚焦显式转场审计，日常日期换算应使用运行时数据库。[文档](https://docs.python.org/3/library/zoneinfo.html) · [测试输出](evidence/tests.txt)

## 阶段和证据

负责人 `/root/p05`，批次 20261201-62de97，P05，类别 C。V0 先验证计数跳过兼容表后确能定位权威头，并用 zoneinfo 证实一个真实半小时回拨。[V0](evidence/v0.txt)

V1 实现本地文件→审计→筛选→JSON/文本。自动测试覆盖跨日跃迁、固定区、半小时夏令时、损坏的输入、切窗边界、权威 64 位时间、每个长度的截断样本。验收以独立标准库和系统工具对照。版本绑定、独立问题和后续改进随批次审查提交记录。原创源代码和样本随仓库提供；运行只需 Python，演示的可选对照工具为系统 zic/zdump。

## V2 · 空窗口的诊断

独立评审在 V1 的 2035 年查询中发现，用户需要自己计算查询与表末的关系。现在文本的 Coverage 行和 JSON 的 selection.coverage 都标记相对显式表的位置。无转场为 no-explicit-transitions。完全在首条之前或末条之后分别为 before-explicit-span、after-explicit-span；位于首末边界之间为 within-explicit-span；跨过一端或两端为 extends-before-first、extends-after-last、extends-both-sides。这些是对存储的整数边界时刻的描述，不解释未来规则，也不保证整个区间适用某个偏移。[2035 示例](evidence/coverage-2035.txt)

## V3 · 核对两个部署

```sh
python tzif.py examples/Example/Harbour --compare examples/revision/Example/Harbour --from 2024-01-01T00:00Z --until 2025-01-01T00:00Z
python tzif.py examples/Example/Harbour --compare examples/revision/Example/Harbour --json
```

以第一个文件为旧部署，在选定窗口按 UTC 秒对齐显式边界。修改统一显示旧、新两侧的偏移、缩写和 DST 状态。边界移动产生一删一增，类型表重排但解析内容相同不会误报。版本、初始类型、footer 分开报告，两边 SHA-256 可发现未改变所选转场的字节差异。返回值 0 表示成功生成诊断，包括发现差异的情况。仅比较所选窗口中的显式边界记录，窗口之前的变化可能影响没有转场的窗口；此报告不判定全时段行为等价。

原创修订样本将夏令时从 30 分钟改为 20 分钟。春季同一时间的跳变大小改变，秋季回拨在 UTC 轴上推后 600 秒。已读回 JSON 并验证三条差异。保存了源码，可用 `zic -d examples/revision examples/revision.zic` 重建。自动测试另覆盖仅 footer 变化、同表自比、无转场及覆盖两端，八项测试通过。[2024 两版对比](evidence/revision.json) · [复验记录](evidence/tests-v3.txt)

当前仍不把 POSIX footer 展开为无限期的推算，不接受闰秒时标。对这两类问题需独立的时标及规则解释器；切换到支持它们的时间换算工具更合适。

## 最终验收

V3 代码版本 `72503aaaa157` 已完成独立复验。与系统库比对 486 个时区文件、44,840 个边界时差值；可报告两版文件的转场增删与改变。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
