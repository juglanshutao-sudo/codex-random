# P07 换乘账本实操终审

通过。初审中途换乘已恢复为少 120 秒，同时保留真正端点的联程复核。服务日、端点与原始时刻表记录号可用于追溯。

独立评审员 `/root/resume_finalpractical`，未参与实现。项目 `/workspace/lab-b91e/transfer-clock--c345--p07`，提交 `d650700e52e3ce33e8e932a53cdd3fb74acb264f`，隔离目录 `/tmp/p07-review-c27uket1/transfer-clock--c345--p07`。Linux、CPython 3.12.14。运行 `python3 -B verify.py` 通过。

## 原反例与 V3 交接

直接对初审独立样本 `/tmp/p07-review-5r65a_8e/tmpec897q4r/case` 运行 `python3 -B audit.py <样本> --date 2025-01-03 --from-stop A --to-stop B --start 24:00:00 --end 24:06:00 --window 300 --format json`，再替换两端查询站。四组 IN→NEXT 均可复现。

| 到达 / 出发 | 分类与原始依据 |
| --- | --- |
| A / B | 序号 2→1，等 180 秒，父站规则 300 秒，余量 −120；transfers.txt 第 2 条 |
| A / HUB0 | 序号 2→0，等 120 秒，未给普通换乘门槛 |
| HUB0 / B | 序号 3→1，等 120 秒，未给普通换乘门槛 |
| HUB0 / HUB0 | 序号 3→0，等 60 秒；transfers.txt 第 3 条触发类型 4 联程复核 |

用项目自带的 `samples/linked` 重跑末项并指定 `--explain`。文本给出到达是 1 月 3 日服务的终点 HUB0[3]、stop_times.txt 第 12 条，发车是 1 月 4 日增开的起点 HUB0[0]、第 13 条，并标出 calendar_dates.txt 第 3 条。能从人读输出找回规则的两侧适用位置。[GTFS 联程规范](https://gtfs.org/documentation/schedule/reference/#linked-trips)

## 真实历史数据

运行 README 中 Cairns 两站查询，改用 JSON，并以 zipfile 和 csv.DictReader 独立查回每条候选标记的到发原始行。2014-06-02 的 3 次到达产生 7 笔候选，14 处引用的车次、站号、序号和服务日时刻均匹配。直接按时、分、秒从原表复算，余量依次是 −240、−300、−120、300、−300、−120、300 秒。首对原始记录为 12197 与 14301。6 月 9 日节假日只得 1 笔，第 37228 和 35716 条记录相隔 540 秒，余量 240。源包 SHA-256 为 ff39d3763a105ae9cdb7a819d3c3350195d2e34ee95e322652e516a1d3d037cc。300 秒属于命令行审计假设。前述证据支持计划时刻与规则审查，未实测车辆联挂或乘客步行时长。[Cairns 归档原件](https://raw.githubusercontent.com/araichev/gtfs_kit/107450ba786bac093c216acaa633f4965671d1da/data/cairns_gtfs.zip)
