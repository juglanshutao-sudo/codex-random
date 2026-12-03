# 观测时刻地球定向表

[V3 独立复验与冻结版本](REVIEW.md)

为一批归档曝光输出 UT1−UTC（秒）和极移 x、y（角秒）。归档员给定一份当时保存的 USNO 发布表、一份闰秒表和曝光的 UTC MJD。每笔结果都带有参与计算的两端原始行号、所用公告等级及输入文件 SHA-256。把交接单与三个输入文件一起保存，同事就能离线复算并追查是否用了预测值。

## 从样本运行

Python 3.10 或更高版本，产品与测试仅用标准库。从项目目录执行：

```sh
python sheet.py samples/finals2000A.daily samples/leap-seconds.list samples/exposures.csv --policy observed -o handoff.csv
python sheet.py samples/finals2016.txt samples/leap-seconds.list samples/exposures2016.csv --policy final -o leap-handoff.csv
```

第一份导出共 9 行，4 行完整、5 行无解。[查看样本交接单](evidence/handoff.csv)。如需接受预测，把 `observed` 改成 `all`。省略 `-o` 可将 CSV 直接交给管道，计数摘要写在标准错误；`-o` 在输入全部成功解析后原子更新输出。格式错误返回状态码 2。单笔无解仍进入正常交接单。

|曝光 MJD|默认策略计算出的 UT1−UTC|如何复核|
|---|---:|---|
|61287|+0.0010332 s|第 1 行 B 终值；极移 x=0.207145″、y=0.338025″|
|61314.5|−0.02279365 s|第 28 行 B 与第 29 行 A 实测 I 的中点|
|61376|−0.0926548 s|第 90 行 A 实测。恰在零时，只取一行。|
|61376.5|留空|右端第 91 行为 A 预测 P。允许预测得 −0.09345795 s。|
|61467.1|留空|右端超出快照，表外查值记为 outside_eop。|

## 换成自己的归档资料

1. 把原始 `finals2000A.daily`、`.data` 或 `.all` 存为独立快照，保留定长空格、顺序和缺栏。程序按 UTC 日历日核对行首日期与 MJD。重复日期、乱序、被截断的非空数值或损坏数值将中止导出。
2. 使用 NTP 格式的 IERS/IANA `leap-seconds.list`，保留 `#@` 失效标记。每一对整数记录该生效零时的 NTP 秒数和 TAI−UTC 秒数。插值所需的两端必须在这份闰秒表的有效区间内。整点读取已发布的 UT1 数值无需闰秒偏差；极移也可独立输出。
3. 准备 UTF-8 CSV，表头为 `id,mjd_utc`，每行写一个曝光名和一个非负 UTC 准 MJD（最多五位整数、十八位小数）。闰秒日的小数部分等于当天实际已过 SI 秒数除以当日总秒数，如 2016-12-31 共 86,401 秒。57753.5 对应 UTC 12:00:00.500。支持重复曝光名，`input_row` 保留输入物理行号。每个格式无效的 MJD 会得到一行 `invalid_mjd`。
4. 选取等级。 `final` 仅接受 B；`observed` 接受 B 和 I；`all` 另接受 P。一个区间两端均须满足策略。用 `ut1_left_grade` 等四列逐端追查。按所需量查看 `ut1_reason` 和 `pm_reason`。

|原因|对应动作|
|---|---|
|outside_eop / missing_day|查找覆盖该曝光的发布表，或找回中间缺失的日记录。|
|missing_value|行上没有完整的可用数值和标志。检查原始行。|
|grade_excluded|检查两端 B/I/P 及交接策略。|
|leap_coverage|取得涵盖两端的闰秒清单。|
|invalid_mjd|修正曝光清单的时标或数值。|

`partial` 表示仍有一类参数可交接。例如仅 UT1 属于预报时，实测极移仍按实测给出。各输入 SHA-256 按文件原始字节计算，CSV 行号从 1 开始；样本 `finals2016.txt` 是四行摘录，源文件的具体行号记录在样本说明中。

## 两处决定数值的机制

USNO 给 UT1 和极移各设一套 A 标志。程序独立选 B 终值；缺 B 时按具体参数的 I/P 标志选择 A。极移的 x 与 y 成对选取。我们的每日快照在 MJD 61315 第一次失去 B，在 61377 第一次进入预测，两个边界相距 62 天。旧表可能省略数值前导零，真实的 1973 首行随附复验。

UT1 插值先移除 TAI−UTC 的整秒台阶。设日内比例为 f、左右 UT1−UTC 为 u₀/u₁、两端 TAI−UTC 为 d₀/d₁，则结果为 u₀ + f[(u₁ − u₀) − (d₁ − d₀)]。正好到右端零时则直接读取新一天的值。2016 年闰秒中点得 −0.40823125 s；直接对原始两数求中点会高出 0.5 s。极移按同一比例分别内插。使用十进制计算，表中只保存有效数字的含义仍应以原始公告精度为准。如需误差协方差、亚日潮汐项、LOD、极轴修正或完整姿态旋转矩阵，应另用相应模型。

## 核验与来源

```sh
python evidence/v0_probe.py
python -m unittest -v
# 独立对照可在另建环境中安装指定版本
python -m pip install astropy==8.0.3
python evidence/compare_astropy.py
```

[数据来源、版本与许可](samples/SOURCES.md) · [参照与验收对照](evidence/study.md) · [各阶段结果](evidence/stages.md) · [跨闰秒导出](evidence/handoff2016.csv) · [独立算法对照输出](evidence/astropy-v1.txt)

## 复核收到的交接单

保存交接单时一并记录当时的策略。在本目录运行下列命令即可从三份来源重新计算每一行，再逐字段核对交接单，分别诊断来源摘要、科学数值、缺行及多行。退出码 0 表示完全一致，1 表示观察到差异，2 表示输入或文件错误。输入必须包含非空曝光 ID；同一 ID 的多次曝光仍由源行号区分。

```sh
python -B verify_sheet.py samples/finals2000A.daily samples/leap-seconds.list samples/exposures.csv evidence/handoff.csv --policy observed
```
