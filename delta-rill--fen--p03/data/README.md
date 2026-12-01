# USGS 事件时间样本

查询 USGS Earthquake Catalog，全球区域，最低震级 1，UTC 2024-01-01 00:00 至 2024-01-02 00:00，按发生时间升序。2026-12-01 UTC 抓取返回 332 条，第一条 00:00:20.753Z，末条 23:50:38.279Z。取原始 CSV 中的 id 和 time 两列，保持返回顺序及重复时间。USGS 可修订历史目录，复现实验使用此目录内冻结的两列文件。[USGS 原查询](https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=2024-01-01&endtime=2024-01-02&minmagnitude=1&orderby=time-asc)

查询返回原文件的 SHA-256 为 b1128ae4c7411d42b422d7d215f64b8ad0e8a6d622e84123a4bc19e95b62df99。两列投影使用 UTF-8、LF、列头 id,time，SHA-256 为 650321aac516ec394e04b795e6ba93c833fa89fa2fdfc363ba356f1503e4b61e。可用下列脚本从已保存的原始 CSV 重建投影。

~~~python
import csv
import sys

with open(sys.argv[1], encoding="utf-8", newline="") as source:
    rows = csv.DictReader(source)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["id", "time"])
    writer.writerows((row["id"], row["time"]) for row in rows)
~~~

followup.py 按 UTC 整数时差计算自 Unix 纪元起的毫秒值。微秒视图乘 1000，秒级视图整除 1000。三个视图均逐值验证编码往返。
