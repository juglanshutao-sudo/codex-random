# Brevet Window · 长途骑行检查站工作单

为美国 ACP 200、300、400、600、1000 km 活动，在出发前用一份路线和班表生成英文骑手控制卡、站长值守单和核算 CSV。示范中的 600 km 骑行实际长 603 km，终点在出发后 40 小时关闭。92 km 站的两班人员在参考窗内覆盖 168 分钟，09:00–09:30 与 11:00–11:08 共需另行安排 38 分钟。

## 运行及打印

需要 Python 3.9+、系统 IANA 时区数据库（Linux/macOS 通常已装，Windows 可运行 `python -m pip install tzdata`）。无其他依赖，正常使用可离线。以下命令在本项目目录运行。

```sh
python3 main.py examples/event.json examples/route.csv --shifts examples/shifts.csv --out july600.zip
python3 -m zipfile -e july600.zip july600
python3 main.py examples/event.json examples/route.csv --shifts examples/shifts.csv --print stations --station MILL
python3 main.py examples/fold-event.json examples/fold-route.csv --shifts examples/fold-shifts.csv --print rider
```

打开 [Mill 站工作单](demo/mill-duty.txt)、[完整骑手卡](demo/rider-card.txt)、[秋季回拨起点单](demo/fall-back.txt) 或下载[整套示范](demo/july600.zip)。打印时选等宽字体、横向 90 字符可容纳的字号并启用换页符。可将上面的 `--print` 命令输出重定向至文件，支持纯文本的打印机可直接接收。骑手卡每两站一节，站长单按站分页，现场可手写日期、盖章、签名与交班笔记。骑手卡不含班组负责人姓名。

## 换成自己的活动

1. 复制 [活动配置](examples/event.json)。`distance_km` 是整数名义距离，`start` 是主办方正式开站时间，`timezone` 为 IANA 区名。起点延发可修正配置后重出整套文件。
2. 编辑 [路线 CSV](examples/route.csv)。每行一个站，保留表头。依次填写唯一 `id`、站点角色 `start/control/finish`、`name`、`address`、主办方允许的完整 `proof` 取证说明、实际累计 `distance` 及 `unit`（km/mi）。可选 `timezone` 留空则使用出发地区。起点里程为零，之后实际累计里程严格递增。终点应在名义里程的 100–120% 内。原始小数最多九位。
3. 编辑 [服务班表](examples/shifts.csv)。`station` 对应路线 ID，`from/until` 为该站当地完整日期及分钟，`lead/service` 填班组与实际服务。每班一行，支持交叠、接班、跨日和站点间切换时区。可省略 `--shifts` 先生成无排班草稿。
4. 日期支持 `2026-07-06T05:00` 与 `2026-07-06T05:00-04:00`。更换夏令时的重复小时须写偏移，跳过的本地时间与不符站点时区的偏移会报错。同一到站或离站时刻应使用对应站点钟面。
5. 重跑 `--out`。错误指出文件及相关 CSV 行号。成功时原子替换整个工作包，失败时保留前一份。班长换班只改班表，地点或里程修订只改路线；站点稳定 ID 可继续关联既有值班记录。时间字段按 UTC 实际分钟计算，再显示为当地日期、钟面和偏移。

## 包内文件

| 文件 | 当班怎么用 |
|---|---|
| rider-card.txt | 每站地址、原始里程、参考/正式窗、服务时段、取证方式与签注栏。 |
| station-sheets.txt | 每站完整班次、班长、服务、净覆盖与未覆盖区间。起点存在缺口时提醒补齐人员。 |
| controls.csv | 原始单位、精确换算 km、规则计时 km、绝对钟面、相对分钟与规则编号。 |
| duty.csv | 每班原始服务时段、负责人、总分钟与班次落入参考窗的分钟。 |
| coverage.csv | 每站窗内的 staffed/gap 分区。重叠班只计一次，接班无缝衔接。无班次时全窗为缺口。 |
| rules.csv | 骑手卡及工作单采用的规则出处。 |

排班按左闭右开区间算覆盖长度，某一分钟的交班不会造成双计。窗口外排班保留在班表与骑手服务说明里。不同服务重叠代表有人值守，具体是饮水还是取证看对应班次的 service。CSV 对以公式触发字符开头的文本加单引号，便于交给电子表格。

## 规则及样例选择

途中站需按路线取证，钟面时窗是配速指导。起点开一小时，计时从正式出发算起。终点按名义里程算开站，关站采用 13:30、20:00、27:00、40:00、75:00 的相应总限时。55.9 mi 先换算到 89.9623296 km，再截为 89 km；途中 200 km 关站参考为 13:20。里程分段先累计精确有理数，再对总分钟就近舍入，半分钟进位。现行 RUSA 规则和所用算法见[资料核对](evidence/references.md)。

路线中的地名、地址、班组、取证方式与示范年份为虚构教学数据；公开样表提供了累计里程及部分期望钟面。工作包供筹备使用。主办方应填写本次活动实际允许的凭证、起点值守与终点凭证收集办法。本工具覆盖 ACP 标准距离，其他 RUSA 项目、LRM、PBP 和砾石/爬升加时另有规则。

## 验证与许可

```sh
python3 tests/probe.py
python3 tests/test_brevet.py
```

[V0 算例](evidence/V0.md) 与 [V1 验证](evidence/V1.md) 保留重跑方式、公开值、分歧及剩余范围。源码和本项目原创内容采用 [MIT 许可证](LICENSE)。外部规则、历史样表和第三方计算器返回值归各自权利人。

## 审查后的改进

V2 将途中建议窗超过正式终点的情况同时标注到骑手卡和 controls.csv，并拒绝分钟超出 59 的 UTC 偏移。V3 在整个活动的 UTC 时间轴上对同名负责人作跨站排班冲突检测，输出 staff-conflicts.csv。用 examples/event.json、examples/route.csv 和 evidence/v3/overbooked.csv 生成工作包，同一人被同时派往两站达 420 分钟。只检查实际重叠，未计路程时间。[重叠记录](evidence/v3/staff-conflicts.csv)

[独立评审与复验记录](reviews/README.md)
