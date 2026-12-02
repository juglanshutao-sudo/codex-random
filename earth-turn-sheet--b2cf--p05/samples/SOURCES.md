# 样本来源与重建

2026-12-02 实际获取以下快照。样本文件保存原始字节。上游链接随发布滚动更新，本项目中的 SHA-256 用于识别当时的输入。归档时应保留现场原文件。

|项目内文件|发布方与原件|SHA-256 与来源行|
|---|---|---|
|finals2000A.daily|[IERS Rapid Service/Prediction Center, USNO](https://maia.usno.navy.mil/ser7/finals2000A.daily)，完整的 181 日发布表|c2e45ecda147d0c65fec4792327ac460b9c2638f67188961971aa74b69f04f51，1–181 行|
|finals2016.txt|[USNO finals2000A.all](https://maia.usno.navy.mil/ser7/finals2000A.all)，2016-12-30 至 2017-01-02|原件 341b52348ea8ce02ca137744a7072c60504fc27d69a2a57b02d891daaa8ccfe4，16069–16072 行|
|finals1973.txt|同一份 USNO 全表，1973-01-02，有省略前导零的 B 终值字段|原件同上，第 1 行|
|leap-seconds.list|[IANA 发布的 IERS 闰秒清单](https://data.iana.org/time-zones/data/leap-seconds.list)，完整文件|db5a895f16853b03bfc865e8d68f9fc8710ef1740e3400c701cd46a5bbbc3433，至 2027-06-28 零时失效|

历史摘录的重建命令为 `sed -n '16069,16072p' finals2000A.all > finals2016.txt` 与 `head -n 1 finals2000A.all > finals1973.txt`。来源的公开发行说明允许不限范围分发。[USNO 公开发行声明](https://maia.usno.navy.mil/information/eo-faq)。IANA 闰秒文件第 50 行明确声明属于公有领域。两份曝光 CSV 以真实表的边界构造，编号为演示用途。测试脚本另在内存中注入缺日、独立预报标志、部分缺栏及无效日期，不把它们标记为原始发布记录。
