# P06 独立终审 · 旧报表恢复与五分钟比较

**通过。** 终验版本 72810e4044a50039653f04632ba339272e59a091，/root/p01，2026-12-03 UTC。核验提交对象 SHA-1，独立副本 /tmp/cc15-p01-final/P06。Linux、Python 3.12.14。重读 write_reports 的预备、备份、替换、回滚与五分钟区间归日逻辑。

重跑 V1 反例，已有 CSV 的内容设为 “original report” 加换行，令 JSON 的父目录不存在，使用真实日/小时两表及阈值 10、20 °C。退出 2，已有 CSV 的字节保持原样。换成不存在的 CSV 后同样退出 2，未生成该文件。合法两路径正常产生 CSV、JSON，分别重新读取。完整 `python -B -m unittest discover -q` 通过 13 项，包含在第二文件正式替换时注入错误并检查回滚。旧报表损失问题已闭环。文档准确说明跨文件发布间隔、多写者和系统断电的边界。

运行 `python -B prepare_sample.py --products subhourly --out ../p06-source` 重新取得 NOAA 年表，SHA-256 为 54954cd5059617bfe257cd5ac77f3bd43b2c3b4a0c30ee02e41a678ffc938e6f；子集 4,032 行的 SHA-256 为 b5fcbef33702472c3a53e900f0ae894dee91febecec532cb44411b892910b0cb，与归档逐字节相同。运行 README 的三输入 CLI，重开导出。独立用 Decimal 读取新取的数据，给每个区间末时刻减一分钟以确定所属日，各日只在 288 格齐备时累加各格截阈后温度/288。14 天中 13 天齐备，5 月 6 日有 286 格，结果保留为空。五分钟累计 68.9284722222222222 °C·d；程序报告 68.92847222222223。小时减五分钟总差 +0.1339571592，最大片日差发生在 5 月 2 日（−0.0635782164）。[NOAA 来源](https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01/2024/CRNS0101-05-2024-NE_Lincoln_8_ENE.txt)

新增维度明确限定为同站、同阈值、两种时间分辨率的共同有效日对照。区间内部跨阈以及其他站点气候差异不在本次实测范围。
