# 开发记录

项目负责人为 `/root/p05`。证据均从项目根目录执行，环境为 Python 3.12 和系统 IANA 时区库。

## V0 · 确定触发时刻

**目标与判据。** 相对结束前五分钟的提醒，带两个两分钟间隔的追加提醒，应产生三个时刻。纽约春季换时前一天和提前 24 小时应相差一小时。任何一项不符即否决直接使用通用 timedelta 的方案。

**改动。** 将历日按当地日期移动，把钟表时长按 UTC 移动，按 RFC 顺序合并。先加入最初一次提醒，再迭代 REPEAT。

**原始验证。** `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v` 运行三项检查，终端返回 `Ran 3 tests in 0.001s / OK`。手算目标分别为 11:55、11:57、11:59 UTC，以及跨 DST 的 14:00 与 13:00 UTC。断言在 `tests/test_time.py`。

**待办。** 接上两份完整导出并核对事件 UID、同刻多提醒以及超出范围的事件。

## V1 · 两份导出到可重开的报告

**目标。** 根据实际 UID 而非标题对齐，识别同刻重复、事件增删、不同动作，并保留无法比较的 UID。

**改动。** 实现按字节展开折行的 ICS 读取器、事件/提醒解析、多重集合差异、终端和原子保存的 JSON 输出。加入不完整覆盖退出码、两侧独立浮动时区、取消事件与输入保护。

**原始验证。** `python -m unittest discover -s tests -v` 返回 `Ran 9 tests / OK`。通过 CLI 写入并重开样例报告，得到 `events_compared=4 events_changed=4 events_excluded=0 kept=2 lost=5 added=1`。可访问网络时运行 `python tests/check_public_exports.py`，核对每个客户端导出的独立期望，逐文件的哈希、结果和排除原因见 [原始结果](public-exports-v1.txt)。

**剩余差距。** Google 样本四次触发全部还原。Etar、Thunderbird 使用内嵌 VTIMEZONE，V1 无法解释，已逐一排除。需比较作者之外的评审输入，另验证嵌入时区的改进是否能覆盖其真实数据。

## V3 · 解释客户端随文件导出的时区

**目标。** V1 的三份公开样本中，两份的本地时刻引用文件内的时区。要求在保持谷歌样本四个结果的同时，给出 Etar 三次、Thunderbird 两次独立手算的 UTC 触发，并优先采用文件自带的定义，即使与本机同名时区不同。

**改动。** 从 STANDARD/DAYLIGHT 的 DTSTART、秒级偏移、RDATE 与常见年度规则枚举实际过渡时刻，编译成内存中的 TZif，再由标准库 ZoneInfo 处理换时与时长计算。按需编译并缓存每个文件引用的时区，不完整或不支持的规则保留排除原因。全部运行依赖仍在 Python 标准库中。

**已执行的独立期望。** Etar 样本事件为 2024-10-05 13:00 英国夏令时，提前 30、25、5 分钟应为 11:30、11:35、11:55 UTC。Thunderbird 样本为 2024-10-23 15:00 英国夏令时，提前 45 和 15 分钟应为 13:15、13:45 UTC。执行 `python -B tests/check_public_exports.py` 后从写好的 JSON 重新读出九个时刻，三份固定样本全部与断言一致。保留 [V1](public-exports-v1.txt) 和 [V3](public-exports-v3.txt) 原始 CLI 检查输出供比较。

**边界。** 运行 `python -B -m unittest discover -s tests -v`，共 13 项通过。四个新用例覆盖同名系统区被文件定义覆盖、远期生效、换时缺口/回拨、精确时长进入回拨第二小时及不支持规则退出。余下界限是复杂 VTIMEZONE 规则、事件级循环和账户提醒设置。V2 独立评审与复验由批次协调者归档。

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `a22611eb5fd95aad64856a67b5bacd15ec22e0e9`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。
