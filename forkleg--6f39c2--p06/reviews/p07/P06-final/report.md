# P06 · 独立终验

审查者 /root/p07；责任人 /root/p06。复验指定提交 1d9bf1e0e930fdf9f1987ddf72030d8d7ddb64ca（/workspace/review-6f39c2/1d9bf1e0e9/forkleg--6f39c2--p06），Linux CPython 3.12.14。forkleg.py SHA-256 为 6cd0a51d2bb591935c815cf8e9b4819c57e33e5c2df1fd268d4508e6b0ddd115，原始松林 XML 为 df476a3ef8687efd498040cfc35bee72cfe94fe28af65239faa8fdf7dd0a1c29。复核者只运行快照，未编辑实现或样例。

**结论：V1 两项独立发现均已关闭，V3 的对手中位数、教练文本和双时间来源通过实测。在已声明的个人赛分段范围内支持通过。** 核对修改后的资格判定、缺成绩映射、终点差分和剔除本人的中位数实现。

| 初评 | 相同原始输入重新运行的结果 | 判定 |
| --- | --- | --- |
| 高：已作废组别或赛次仍排名 | 原 V1 脚本的两个输入均保留 37 行。101 号第 4 段保留 30 秒，rank=null，n=0。组别为 class_invalidated，单赛次为 race_excluded。 | 关闭 |
| 中：合法的无 Result 报名者使整表失败 | 同一份 38 人次/条目挑战产生 38 条输出（37 原行加一个待发占位），退出 0；原关键段仍为 30 秒、第 3、n=3。 | 关闭 |

独立复现采用 `python3 -B /tmp/review-p07/P06/repro.py`，根目录为上列固定快照，输入摘要沿用 V1 报告中列出的三个 SHA-256，日志 /tmp/review-p07/P06/final.txt。原样例 CSV 与重新导出的文件字节完全相等，JSON/CSV 都有 37 行。

- **新复核案例。** 将 101 号的公布成绩改为 70 秒，增加 23:59:58.95+01:00 起跑、23:01:29.075Z 结束，同一 UTC 日。手算实际经过 90.125 秒，最后规定点在 80 秒，终段应为 10.125 秒。CLI 返回这两个时值并标记 reported_total_differs。教练只筛选 101 号，完整对手仍留下 2 人，第 4 段对手中位数 (10+16)/2=13 秒，慢 17 秒，全组排名 3/3。导出教练文本与 examples/coach-101.txt 字节相同。
- **回归与对照。** `python3 -B -m unittest discover -v` 为 15/15；`python3 -B evidence/peer_oracle.py` 对 750 条含 661 条同速的比较结果无误；四个官方 IOF 原文件经 `python3 -B evidence/check_official.py /tmp/6f39c2-tools/iof-result-{1,2,3,4}.xml` 重跑并符合公布判据。样例 2 为接力，返回 2 符合该程序的个人赛范围。
- **边界。** 时间缺口两侧的规则按显式 SplitTime 执行；被导出软件整条省略的控制点不能从单份结果恢复；当地时间重复的夏令时边界仍取决于文件的时区信息。未将模拟人群中的偏慢段标记率解释为现实赛事误差率。
