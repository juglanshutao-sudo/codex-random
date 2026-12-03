# 独立产品审查

## 第一轮实操 · 4d4f2eca

本目录 git diff 与基线相同。在独立副本阅读 demand.py、check_sample.py、test_demand.py、需求记录及样本的 ReadingType、来源和许可证。对照 Alliance 说明核查 Wh=72、incremental=4、整数读数和十进制倍率。单表固定 UTC 边界的 kW 解释与此口径一致。[Green Button 单位与倍率说明](https://www.greenbuttonalliance.org/poweroftenmultiplier)

- 实跑 python -B test_demand.py，五项测试通过，覆盖多表、缺读、跨界、重叠、同峰。对九日文件执行 meters，再执行 audit --minutes 120 --origin 2014-01-01T05:00:00Z，最后执行 check_sample.py。216 条读数形成 108 个完整块，44 个并列峰，首项 B1#7 与 B1#8 合计 2,730 Wh，两小时平均 1.365 kW。
- 对缓存的原始商业 XML 重新运行半小时审计与独立枚举器，文件 SHA256 为 8780bf959bb099d41de256dfee579364fd478ad0f78f905a1f58d331cdad2432。105,407 条、17,567 个完整块逐项吻合，峰在 2012-06-18 18:30 UTC，六条合计 3,032,270 Wh，结果 6,064.54 kW。首末两个不完整块有诊断。
- 两份负例均只修改九日 XML 的第一条 IntervalReading。第一份复制 timePeriod 并将副本的 start 加 86400 后附在同一条读数末尾。第二份把 value 改成字符串 9_999_999。前者静默采用第一个时间段，后者认作合法 XML 整数，竟把最高块报为 5,000.136 kW，两次均退出 0。period 只 find 首节点，number 直接用 Python int 接受下划线。修正判据为两份输入均退出 2、stderr 指明歧义字段或非法值且不输出可误用的排名；带空白的有效整数及两份原始公开样本继续通过。正常复算成立，异常输入的账单核对待修。本次没有持账单对照实付金额。
