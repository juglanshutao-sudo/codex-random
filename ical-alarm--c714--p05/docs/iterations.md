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
