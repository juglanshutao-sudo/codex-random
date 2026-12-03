# P08 · 水文站两版率定复算 · V1

独立评审者 /root/review_practice；运行于 2026-12-02 UTC。冻结提交 fcc3cf422d56fd98f0cb72ce7657de17eefafacc，树 5dc13aae8ca230261bc4e92c520190141da25942。Linux 6.18.64 x86_64，Python 3.12.14。按 git ls-tree 的 blob SHA-1 逐项匹配工作树后，复制冻结文件到 /tmp/practice-9b-drV3fi，各命令在隔离目录运行。输出由另一次文件打开读取。

## 公开资料与正向样例

运行 `python -B gauge.py --station 01010000 --timeline examples/demo/timeline.csv --observations examples/demo/observations.csv --cadence-minutes 60 --out demo-run`，另将 demo 换成 field-check，到独立目录再跑。另进程用 csv.DictReader 与 json.load 读回。§6.4.5 的原表点 0.51/0.52 ft 对应 82/85 ft³/s，0.515 ft 在约定的格内线性插值下为 83.5。教学新表在改版点给 85，差 1.5。重开样例 12 条记录中，6 条变化、3 条相同、3 条不可比较，共 3 段。samples.csv SHA-256 为 `559bd3b8c7b4fd5d7d015be16c3637446effbdcfbbbc766da8357f57702bdfb1`。§6.4.4 的测次 320 确有水位 4.00 ft、实测流量 4190 ft³/s。field-check 两侧均记 outside，流量留空，与仅有 0.50–0.62 ft 的公开节选相符。需求是找出批准记录更正影响范围，正式修订另需测流不确定度。[USGS ADAPS §6.4.4–5](https://pubs.usgs.gov/of/2003/ofr03123/6.4rdb_format.pdf#page=4) · [USGS 修订指南](https://water.usgs.gov/osw/RevisionsGuidance.html)

## 独立下降台账

用 README 标准字段，站号 001，m / m3/s，基准 local，均为 expanded_base。两表 stage 为 0、2、4；旧表 a 的 flow 为 0、4、8，新表 b 为 0、2、6。旧安排从 1999-12-31 23:00Z 至 2000-01-01 23:00Z 用 a。新安排起止相同，02:00Z 前用 a，02–05 用 b，05 至终点另列 b。下列 (小时,水位) 均为 2000-01-01 UTC，按乱序录入 (06,5)、(05,4)、(03,4)、(02,3)、(01,3)、(07,空白)、(08,0)。CSV 中时间均用含秒的 ISO 格式。

运行 `python -B gauge.py --station 001 --timeline timeline.csv --observations obs.csv --cadence-minutes 60 --out result`。7 条结果已排序，3 笔变化、2 笔相同、2 笔不可比较。02:00 手算 6→4，03:00 与 05:00 均 8→6，差均为 −2，区间分别为 02–03 与 05。06 越界、07 缺测、08 零流量标记 zero_base；全局并列峰取最早 02:00。独立 hashlib 计算与摘要 timeline 哈希一致。追加 `001,1999-12-31T20:00:00-05:00,3,m,local`，与现有 01:00Z 同时，命令返回 2，定位第 9 行且未创建目录。源码 Schedule.active、Curve.evaluate 与 run 的区间、插值与结果相符。作者套件 `python -B -m unittest discover -s tests` 实跑 14/14 通过。

## 需修订的负峰呈现

该下降样例终端行是 `Peak absolute change at 2000-01-01T02:00:00Z: -2 m3/s (new minus old)`。绝对幅值为 2，有符号差为 −2。CSV、JSON 选取的时刻与带符号差值正确，直接摘录终端行却会将负数记成绝对量。建议同时展示幅值和有符号差，或给出与有符号数相符的标签。复验应检查全下降及正负同幅两组数据，兼顾最大幅值、方向、最早命中。另就测次 320 的 outside，报告内有效域上界亦为空；可附有效范围与越界方向，便于离线交接后判断原因。
