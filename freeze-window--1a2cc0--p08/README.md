# 测站无冻期年历

Madison 机场 2000–2024 年的逐日最低气温显示，**5 月 15 日到 10 月 1 日**有 **20/25 年（80%）**全程高于 0°C，另 5 年出现过冻结。将试种区间延长到 **5 月 1 日至 10 月 10 日**，全程无冻的年份降至 **6/25（24%）**。两段统计都覆盖每一个窗口日。

![Madison 机场 25 年的冻结日期与试种窗口](examples/madison-window/calendar.svg)

## 重算自己的种植窗口

Python 3.10 或以上，标准库，无需安装依赖。在本目录运行，指定新输出目录。示例可离线重算。

```sh
python freeze.py examples/madison-2000-2024.csv my-calendar
python freeze.py examples/madison-2000-2024.csv wider --start 05-01 --end 10-10 --threshold 0
python freeze.py USW00014837.dly hard-freeze --from-year 2000 --to-year 2024 --threshold -2.2
python verify.py
```

前两个命令使用[内附观测](examples/madison-2000-2024.csv)。第三个命令读取自行下载的[NOAA 单站 .dly 文件](https://www.ncei.noaa.gov/pub/data/ghcn/daily/all/USW00014837.dly)。输入只包含一站；可导入其他北半球站点。标准 CSV 必须有以下列。日期使用 YYYY-MM-DD，温度单位为摄氏度，空温度或 -9999 表示缺值，非空质量旗排除该日。额外列可保留，行可以乱序。

```csv
station,date,tmin_c,qflag
USW00014837,2002-05-17,0.0,
USW00014837,2002-05-18,-2.2,
```

## 查一次真实遭冻

1. 用浏览器单独打开[年历](examples/madison-window/calendar.svg)。按 2002 年这一行，最后春冻为 05-21，首次秋冻为 10-07，期间有 138 个无冻日，窗口结果为 Froze。斜纹为两端均计入的试种区间。
2. 点击年历左侧的 2002，进入[该年度证据](examples/madison-window/evidence.html#y-2002)。点击当天首冻 05-17 可直接跳至当天的气温及质量行。年历顶部可下载两个 CSV。
3. 在[年表](examples/madison-window/years.csv)筛选 2002。140 个试种日中有 4 个冻日；首次落在 05-17。该年的首个窗口冻日和该年的末次春冻是两个不同问题。
4. 在[日表](examples/madison-window/daily.csv)筛选 2002-05-17 至 05-21。最低气温依次为 0.0、−2.2、−0.6、1.7、−1.1°C。阈值取 ≤0°C，5 月 20 日是这五天中唯一的暖日。日表可直接再次导入，保留缺行、缺值与质量旗的区别。日表同时给出实际最低温、原旗、质量原因、冻暖状态及是否在窗口。
5. 在[统计表](examples/madison-window/summary.csv)查所有年份的分母。clear / decided 是在可判年份中的全程无冻比例。若有未知年，另列将所有未知年分别视为遭冻或无冻时的全体适用年份比例下界、上界。

## 年份与缺测的读法

- 本工具固定春季为 01-01 至 07-31，秋季为 08-01 至 12-31。温度等于阈值即判 freeze。只有可靠的逐日最低**空气温度**进入计算。作物叶温、地面霜与未来天气需另行判断。
- 春末冻、秋初冻的状态为 confirmed（边界可确定）、none（该季每日可信且均高于阈值）或 unknown（缺测可能隐藏更靠近夏季的冻日）。年表中的 observed 日期保留已见到的极值，即便边界仍待确定；图上不把这些候选日期画成确定支点。
- freeze_free_days 计两次已证实冻日之间的日数，扣除两个冻日本身。某半季完整无冻时计到当年 1 月 1 日或 12 月 31 日，全年无冻为 365 或 366 天。若缺日影响边界，天数留空。某次冻日之前的春季缺日，或之后的秋季缺日，不会推翻已证实边界。
- 试种的两个端点都计入。窗口内发现可信冻日就记 freeze，剩余日的缺测仍保留。全窗口都有可信记录、且都高于阈值才记 clear，其余记 unknown。指定端点为 02-29 时，平年记 not_applicable，从适用分母中扣除。零分母的比例留空。
- 默认包括首末输入年及中间整年；只给半年的记录仍按全日历标出遗漏。同一年内可用 --start 和 --end 选任意月日。数据中的重复站日、多站、非有限数和无匹配数据均报错。对已存在的输出目录会报错。冻结事件依本站实测阈值判断，适用于历史复盘。

[参照、公开需求、来源和对照数据](evidence/references.md) · [研发步骤](evidence/iterations.md) · [V0 探针](evidence/v0_probe.py) · [V1 验证日志](evidence/v1-checks.txt)
