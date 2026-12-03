# 终审 · 来源与实物登记

独立评审人 `/root/fieldreview`，2026-12-03。冻结版本 `6f7f1e1f`，Linux，独立项目副本。**通过。** 首轮三个反例均已关闭。

|首轮问题|对最终版本的直接检验|
|---|---|
|F22 的问号错列|重新查看 CAT 1499 附录 4 网格，并重新导出。F48D 的明细为 EVE 2%、直径“?”；同地层 DJ 的问号位于 Comments，明细保留其指代未明。按地层所得 F02、F07、F22、F25 片数依次为 1、12、2、1，重量为 13、18、2、9 g，与表 6 一致。全场 16 片、42 g、0.11 EVE。[CAT 1499 附录 4](https://catuk.org/wp-content/uploads/2025/05/CAT-report-1499.pdf#page=33)|
|带换行地层拆散地层报告|直接使用初审保留的 F07 换行样本，退出 2，诊断指向 context 所在记录，没有输出目录。另将来源备注分成两行，成功保留原文，明细给出物理行 3 至 4。|
|竞争进程的空目标被替换|沿用初审 16,000 批数据，启动正式 CLI，暂存出现后由另一个进程创建原定目标。CLI 退出 2，原 inode 和空目录均保留，父目录仅余该目标。|

V3 的 coverage.csv 在 F22 将 1 片、1 g 列为已测、0.02 EVE，另一片 1 g 列为未载、EVE 留空。两批各占本组 50% 重量。F07 的 12 片、18 g 均属未载；其重量已计入全场。分母与来源实物记录吻合。

实际运行 `python3 -B -m unittest discover -s tests -v`、`python3 experiments/check_demo.py` 和 `python3 experiments/publish_race.py`。13 项测试全过，五组归档共 35 个文件逐字节重现。平台取证限于 Linux，Windows 与 macOS 发布分支未执行。本次查核范围内无未闭项。
