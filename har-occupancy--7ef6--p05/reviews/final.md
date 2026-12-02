# P05 独立复验 · 请求占时对照

**通过本次独立研发验收。** 评审 `/root/practice_review`，未参与实现。项目 `20261201-7ef6eccb27-P05`，V3 复验快照 `a4f284d71e04136394bcf2b3414084ae88714700`，25 个目录文件与 Git 归档逐字节相同。Linux x86_64、CPython 3.12.14，2026-12-02 UTC。

- **P05-01 关闭。** 在冻结版本重做原 V1 反例。把 `time` 和 `timings.wait` 同设为 `0.000000500000000000000000000000000001` ms 的单条 HAR 请求，通过 `python clockhar.py compare FILE FILE --strict --json` 得到跨度和 wait 均为 1 ns，与独立 Fraction 半偶舍入一致。源码先精确移动十进制指数再舍入一次，两个调用路径均经过。
- **核心操作。** `python clockhar.py compare examples/sequential.har examples/parallel.har --strict --json`，保存再读回 JSON。两边各 4 请求，峰值 1→3，墙钟 362.567→125.682 ms。独立制作双组、偏移时区、同刻边界、零长锚及匿名记录，按组重开直方图仍为 0/1/2 并发对应 5/10/5 ms，输出没有测试 URL 或组 ID。组模糊、strict 碰到缺失时长均以 2 退出。
- **深化。** 重开 `examples/paired/` 的四份冻结 HAR，在两种时钟均确认总变化等于 `span_components` 之和。Playwright HAR 的变化是 −266.983 ms，其中闲置 −26.287、累计工作 −23.913、并发项 −216.783 ms；Performance Timeline 是 −266.300 ms，无完整阶段计时。另加一条被排除的请求，阶段分母含该请求，`complete_delta` 为 null。schema 确为 2。
- **命令与限制。** 在项目目录运行 `PYTHONDONTWRITEBYTECODE=1 python verify.py`，退出 0，1000 项 raster 比较、9 个精确边界、覆盖率与双时钟回放通过。该结论基于冻结 Chromium 记录和独立构造输入；两个时钟来自同一浏览器，无法据此判断其他 HAR 导出器行为，也没有从算术分量推断因果。研发复验范围截至所引提交。
