# Busy Veil · 只发布忙时

排班者可用本地日历生成一个限定时窗的 VFREEBUSY 文件，再主动交给日程协作者。标题、身份、地点、与会人、原事件 UID 及每个原事件的边界均不会被复制到文件。当相邻事件连续时，接收者看到一个时段。时间段本身仍可揭示生活规律。

## 使用

需要 Python 3.9+，TZID 和全天日期支持依赖系统 IANA 时区库。本项目只用标准库。从本目录执行：

```sh
python busyveil.py examples/team.ics /tmp/share.ics --from 20261102T140000Z --until 20261102T180000Z
cat /tmp/share.ics
python -B -m unittest -v
```

示例中纽约时间 08:00–10:00 的活动与 UTC 15:00–16:30 的活动相接。裁至窗口后，文件只有 UTC 14:00–16:30 一段。一项透明活动不计入。打开 [实际导出](examples/shared.ics) 可直接核对。每次发布新建 UID 并填入当前 UTC 发布时刻，可重建相同区间。输入包含合成的私密标记以供回归验证。

## 支持的日历与失败处理

* 读取一个 UTF-8 的 RFC 5545 2.0 公历 VCALENDAR，内含显式 VEVENT。支持 CRLF、LF 与折行。每个活动需要唯一 UID、UTC DTSTAMP 与 DTSTART。时间可为 UTC 或有明确系统 TZID 的本地时间。发布边界必须使用 UTC。
* 全天事件使用 DATE，必须显式指定如 `--date-zone Europe/Berlin`。缺省结束为下一当地午夜；有 DTEND 时按排他边界处理。无结束时间的瞬时 DATE-TIME 不占用时间。重复及模糊的时区时刻、跳时空洞都会提示改用 UTC 实例。
* TENTATIVE 和 CONFIRMED 均占时；TRANSPARENT 与 CANCELLED 不占时。先校验，再丢弃无占用事件。全窗裁剪并合并重叠和紧邻区间。全部为空时仍可导出空 VFREEBUSY。
* 重复规则、例外、未展开的 UID 修订、嵌入 VTIMEZONE 或 VALARM、DURATION、非白名单属性及 X- 扩展被整份拒绝。请从来源导出已解析的显式实例。工具接受数据上限为 16 MiB；这是一份有界发布器，未承担通用日历兼容功能。
* 参数或日历有误返回 2。对输入内容的诊断仅给行号和固定原因。文件完成验证后在目的目录创建临时文件并原子替换；同一输入输出文件会被拒绝。请先查看输出，再自行决定分享范围。

## 需求、参照与技术选择

Google Calendar 的 “See only free/busy (hide details)” 共享等级证明用户有只披露忙闲的真实工作流。固定时窗、离线交换文件能否减少用户操作是本项目推断，未进行用户访谈。[Google Calendar](https://support.google.com/calendar/answer/15716974?hl=en)

批次调研实际查看了上述产品帮助、RFC 5545 的 VEVENT 及 VFREEBUSY 语义与 ICAL.js 的 occurrence 展开示例。以白名单序列化兑现隐藏详情，以 UTC 时段和排他终点对照规范，以拒绝未展开实例防止静默漏报。未实测 Google 导入或大型日历服务器互通。[RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html) · [ICAL.js 用例](https://github.com/kewisch/ical.js/wiki/Common-Use-Cases)

## 验证记录

V0 先在合成日历中跨越窗口、接合两个活动并丢弃透明活动，产出单条占用区间。[输出](examples/shared.ics)

V1 完成内容行解析、事件身份校验、折行、UTC 和本地时钟解析、全天 DST、失败关闭、单用途 CLI 与原子保存。使用独立的秒格集合核对 500 组区间并集，测试缝隙/重叠、敏感字段、未知语义、旧文件保护、夏令时与输出白名单。[测试记录](evidence/tests.txt)

P07 · batch 20261201-62de97 · 负责人 /root/p07。代码和样例为本项目创作，运行时依赖 Python 与系统时区数据。本阶段提供可独立运行的待审版本。
