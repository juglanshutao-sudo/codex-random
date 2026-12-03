# Datum Pier · 潮位站基准核验

在旧金山站 9414290，2000 年 1 月 1 日 00:00 GMT 的小时水位为 MLLW 以上 0.518 米。选择 1983–2001 基准期出版表后，同一点位于 MHW 以下 1.077 米。可逐行核对该站 11 枚标石，再把输入、换算路径、闭合差和判定一起交给接手人。[NOAA 小时水位](https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?begin_date=20000101&end_date=20000101&station=9414290&product=hourly_height&datum=MLLW&time_zone=gmt&units=metric&format=json) · [NOAA 出版表第 9 页](https://tidesandcurrents.noaa.gov/benchmarks/9414290.html)

## 运行与交接

在本目录运行，需要 Python 3.9 或以上、支持创建硬链接的本地文件系统。全程使用标准库，不需联网。已在 Linux + Python 3.12.14 下验证。

```sh
python3 -B pier.py audit examples/observed.json
python3 -B pier.py audit examples/sheet.json --save my-review.json
python3 -B pier.py reopen my-review.json
```

第二条命令需要新的输出文件名。报告内含案件字段、原始基准文件和标石 CSV，搬到另一目录后可用同一版程序离线重算。第三条会验证输入摘要、重算每条结果并比对旧结果。SHA-256 用于检测文件变化。报告的 result.observations[].path 是各段对观测高度的加数，direct_checks 列出直接覆盖这对基准的标石。随包可重开的真实观测成果在 [新版观测报告](evidence/v3/observed-report.json)。重开旧报告时先按原版规则校验历史结果，再显示当前版的审定。

## 换自己的输入

1. 复制整个 examples 目录为自己的工作目录。编辑工作目录中的 sheet.json 或 mdapi.json，把 observations 中的 id、station、epoch、unit、from、to、height、source 改成记录原值。高度是向上为正的十进制字符串，低于基准面可为负。source 填观测出处、时间或档案编号。
2. 在 reference.file 选择同站单一期的 NOAA 公布表 HTML（kind 为 sheet）或带 self 的 metric MDAPI datums.json（kind 为 mdapi），并在 reference.source 写原始地址。每个案件只选择一张基准表。相对路径以案件文件目录为起点。
3. 按 [标石 CSV 样例](examples/sources/9414290-marks.csv) 的八列表头录入同一标石在两个基准上的独立出版值，逐行填写站号、历元与单位。marks.source 填标石资料出处，至少一行。两份输入各自用 step_m 声明出版步长。支持 0.1、0.01、0.001、0.0001 米，数值须落在声明的网格上。标石的出版精度不同时，可加第九列 step_m，逐行填写该标石两读数共同采用的步长，空白沿用 marks.step_m。
4. 用 audit 计算并保存。单条观测填错时，程序列出该行拒绝原因，同批其他合法观测仍可查阅。任何标石不闭合、错站或错期则暂停整张表的换算。修订输入后使用新文件名留下第二版。

跨站、跨期、未列基准的例子可以直接运行，返回码为 2。返回码 0 表示审核项目全部通过，1 表示输入结构、读取、写出或归档复核失败。

```sh
python3 -B pier.py audit examples/scope-errors.json
python3 -B pier.py audit examples/mdapi.json
python3 -B -m unittest discover -s tests -v
```

## 如何判断 1 毫米

设两个面 A、B 在表内原点上的高程为 zA、zB。B 比 A 高 zB − zA，观测高度换算用 hB = hA − (zB − zA)。标石独立给出的差值为 H_A − H_B。闭合残差取“标石差减表列差”，全程用十进制。原点的高程按定义为零。

| 9414290 · 1983–2001，米 | 180 1936 | BM 174 1925 |
| --- | ---: | ---: |
| 出版标石的 MLLW 高程 | 3.972 | 5.013 |
| 同一标石的 MHW 高程 | 2.378 | 3.418 |
| 标石给出的 MHW 升高量 | 1.594 | 1.595 |
| 相对出版表 1.595 的残差 | −0.001 | 0.000 |
| 相对 MDAPI 1.594 的残差 | 0.000 | +0.001 |

采用就近舍入模型，每个独立出版读数至多偏离半个步长。两次标石读数相减合计一个标石步长；表中每个独立的非原点高程再贡献半个基准表步长。四个读数全用 0.001 米时，上界为 0.002 米。出版表以 MLLW 为原点，其与 MHW 的上界为 0.0015 米。程序按绝对残差含上界验收。这个保守界只判断出版舍入相容性；仪器误差、沉降及观测质量另需材料查验。

MDAPI 以 STND 为原点，MHW 与 MLLW 分别为 3.416 和 1.822 米。选择该表时，2.000 米 MLLW 换为 0.406 米 MHW；选择出版表则为 0.405 米。两次计算各自保留来源。本站 NAVD88 有表列关系，但示例标石只提供 MLLW 与 MHW 双高程，所以对应 NAVD88 的输出会明确标注缺少该对的直接标石核验。[站点 MDAPI 原始记录](https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/9414290/datums.json?units=metric)

## 多枚标石如何共同约束偏移

同一对基准的所有标石与出版表要共享一个真实偏移。报告中的 pair_intersections 列出统一方向后的最大下界和最小上界。两个区间刚好相接时，共同值可行。若下界超过上界，终端列出提供两端的标石和缺口。下例还反写了其中一行的基准方向，结果是 1.595 − 1.593 = 0.002 米，暂停整案换算。

```sh
python3 -B pier.py audit examples/pair-conflict.json
python3 -B pier.py audit examples/triangle-conflict.json
python3 -B pier.py audit examples/triangle-mixed.json
python3 -B pier.py audit examples/triangle-feasible.json
```

前三条为合成反例，返回 2；最后一条是闭合的三基准正例，返回 0。后三个案件沿用 NOAA 的真实 MDAPI 高程表，标石高度为专门检验算法设定的数值。

对于三个及以上基准，每个有界的高程差都表示为两条反向不等式，并加入每个表列基准相对共同原点的舍入范围。沿闭环相加，左边应为零。若右边所有上界的和为 −0.0009 米，至少有 0.0009 米无法闭合。network.cycle 记录一个确实矛盾的闭环，每段列出方向、上界、标石/表列来源与标石行号。更复杂的案件可能有多个冲突，报告给出其中一个证明；该缺口只对应所列闭环。

可行时，network.witness_elevations_m 给出一组同时满足全部约束的参考面标高。rise_ranges 列出所查询基准对的最紧升高量区间，upper_path 和 reverse_upper_path 可分别加总复核上界和负下界。换算点值仍采用所选官方表的中心值；若中心值落在共同范围外，终端会指出。应用这些范围只需输入材料的舍入假设，对标石观测的统计独立性及仪器精度没有作额外验证。

## 需求、资料与适用范围

| 公开参照 | 实际使用与差距 |
| --- | --- |
| [CO-OPS 基准说明](https://tidesandcurrents.noaa.gov/datum_options.html) | 潮位基准有地域性，站点零面有自己的来历。工具要求观测、标石与表内站号和历元相符。 |
| [Published Bench Mark Sheet](https://tidesandcurrents.noaa.gov/benchmarks/9414290.html) | 在公开第 9 页读取基准关系和 11 个具名标石的两列高程。HTML 解析已用该版表头实测；格式改变时需重新核对。 |
| [MDAPI 说明](https://api.tidesandcurrents.noaa.gov/mdapi/prod/) | 直接读取单站 datums 的 epoch、units、self 及高程项，排除潮差和时间间隔。使用范围限米制、七位站号、已识别高程名称。 |
| [NOAA VDatum](https://vdatum.noaa.gov/vdatumweb/) | VDatum 有区域、坐标及网格模型。本工具按站内表列关系工作，不能据单枚标石推广到另一站、另一历元或海岸其他位置。 |

两份原始发布文件及小时水位原始响应于 2026-12-03 UTC 获取。CSV 为该表第 9 页标石数字转录。observed.json 使用小时响应的第一条。sheet.json、mdapi.json 中两条高度为教学设定。资料作者为 NOAA / NOS / CO-OPS，修改后的案例和计算结果由本工具生成。依据 NOS 使用说明，通常可署名复用其公共领域材料。源码和测试为本项目编写，无第三方运行依赖。[NOS 资料使用说明](https://oceanservice.noaa.gov/about/faq.html)

批量原始小时记录的质量标记仍在本地原始响应中；本程序接受资料员录入的高度，未实现潮表下载、时刻筛选或仪器质量审核。未在其他站点和操作系统上完成实测。作业及独立复验记录见 [版本记录](VERSIONS.md)。
