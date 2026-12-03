# P07 探空气压层水汽积分 · 独立实操审查

作者 `/root/p07`，普通独立审查人 `/root/flowreview`（非 Dot，未参与制作）。在冻结提交 `3dbcffed5ad30571b2226c963e495fc96e1690bf` 的 `sounding-column--cee797--p07` 中读过 brief.json、README、column.py、test_column.py、data/ 的三份实录及合成输入、evidence/reference_metpy.py、metpy-output.json、real.json 和 partial.json。验收取自 brief 的用户动作、机制、test 和作者的输入约定，即在任意气压层估计可降水量、定位插值、缺层和数据来源。

## 独立运行

- `python -B column.py list data/AQM00091765_2026010100.txt` 输出 `AQM00091765 2026-01-01T00 302 1`。将本机同一 NOAA 原 ZIP 的首 303 行逐字节与包内摘录核对，文件相等，摘要为 `e18acb3fd1e7088b9b4f682304d2181a2513b7ae9c9903ff047c6e0d97ee4c9f`。
- `python -B column.py integrate data/AQM00091765_2026010100.txt --station AQM00091765 --utc 2026-01-01T00 --bottom 1000 --top 500 --format json` 得 complete、91 段、500 hPa、43.74967884257379 mm，另有 57 行不可定位。发布的同 92 层 MetPy 1.7.1 结果为 43.71329451359477 mm。复核机默认环境没有安装 MetPy，此处只核对其冻结基准，未另跑 MetPy。
- 同样运行 `integrate data/metpy-example.txt --station ZZM00000001 --utc 2000-01-01T00 --bottom 985 --top 925 --format json` 得 7.214882961915955 mm。独立从纸面 Bolton 公式算三个混合比，对两个线性段分别用原函数求裁剪区间积分，得 7.214882961915961 mm。两边界均非源点。改用 `data/missing-middle.txt --bottom 990 --top 910` 得 partial、30 hPa、3.530633133105221 mm、整柱 null；令上下界同为 930，退出 2。运行 `python -B -m unittest -v`，11 项通过。

## 发现及复验要求

1. **损坏的数值字段可能进入整柱。** `column.py:58` 对定长的输入片段直接调用 Python `int`。在 `data/metpy-example.txt` 的第一条层记录中，将 Python 切片 `row[34:39]` 替为五个 ASCII 字符 `'  1_0'`，标准入口用 1000–900 hPa。首层竟得到 `depression_c=1.0`，报告 complete、退出 0。该字段含非十进制数字分隔符，误读了气象资料。请作者校验 IGRA 固定列中的整数记号，复验该行输出 depression_unreadable、含其区间不可积，其余端点仍正常；旧的 −8888、−9999 例需继续区分。
2. **列表可列出不存在的 UTC。** `column.py:21–26` 只对层数做数值处理。将上述样例表头的 `2000 01 01 00` 替为 `2000 32 97 77`，`list` 返回 `2000-32-97T77`、退出 0；以该时间查询亦得到 complete。请作者按 IGRA 日期和小时定义独立验证，保留规范中的特殊表示，同时对上述不可能日期返回含行号的错误。

有效资料的数值、分段、覆盖和溯源通过本轮检验。压力不可定位的记录、极冷层液水公式、最大跨层阈值是明确的方法边界。尚待在新基线复验两个错误输入。