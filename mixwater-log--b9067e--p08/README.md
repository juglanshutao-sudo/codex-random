# 面团水温校准簿

把温度计放在搅拌机旁。开机前记下室温、粉温、用水和种温，停机后立即测出缸面温。下次做同款面团，校准簿会从这些记录反算摩擦因子，给出这一锅的建议水温，并列出依据的批号。

## 先看一张用水单

在本目录运行。需要 Python 3.9 或更新版本及其标准库 sqlite3。无需安装第三方包或联网。

```sh
python3 mixwater.py demo
python3 mixwater.py --json demo
```

夏季法棍的已发表读数为室温 73°F、面粉 73°F、poolish 76°F、水 67°F、出缸 78°F。四因素反算得到 23 Δ°F。演示将下一锅目标设为 77°F，其余条件相同，建议用水 63°F。程序会标出这一目标和水温均超出唯一一次观测。演示使用内存账簿。[实际用水单](evidence/summer-ticket.txt) · [机器可读报告](evidence/summer-ticket.json) · [原始试拌报道](https://www.kingarthurbaking.com/blog/2018/08/27/determining-the-friction-factor-in-baking)

## 记入自己的第一锅

以下命令展示一组构造数据。实用时换成自己的工艺、批号、日期及测温读数。默认写入当前目录的 `mixwater.sqlite`。可在子命令前用 `--book 路径` 为不同厨房分别建账。

```sh
python3 mixwater.py profile tin900 --mode straight --recipe '900 g 白吐司' --mixer 'A 台立式机' --schedule '慢档 3 分 + 二档 4 分' --load '900 g'
python3 mixwater.py record tin900 b001 --on 2026-11-30 --unit F --room 74 --flour 72 --water 58 --actual 76
python3 mixwater.py list
python3 mixwater.py history tin900
python3 mixwater.py plan tin900 --unit F --room 74 --flour 72 --target 76 --available 60 68
```

最后一行得到 58°F，低于该班的 60°F 下限。用水单保留理论水温和供水判断，同时算出该班供水下模型可达的出缸温度。含预发酵种的面团用 `--mode preferment` 建工艺，记录及计划均须加 `--preferment 种温`。两种工艺的一次录入均用一个温标，下一次可以切换 `--unit C`。若改变揉面设备、程序、面量或配方，另建一个工艺编号。

## 原目标所需的水太冷时

下列两张单都使用同一锅已发表的法棍记录校准。下一锅的环境与供水均为演练条件。

```sh
python3 mixwater.py --book published.sqlite import examples/published.json
python3 mixwater.py --book published.sqlite plan summer-baguettes --unit F --room 90 --flour 90 --preferment 90 --target 77 --available 60 70
python3 mixwater.py --book published.sqlite plan summer-baguettes --unit F --room 90 --flour 66 --preferment 67 --target 77 --available 60 70
```

第一张单的理论水温为 15°F，低于常压清水冰点。固定这组原料时，用 60–70°F 清水，按唯一一次历史因子推算的出缸温度为 88.25–90.75°F。若配方仍要求 77°F，可以重测调整后的原料。第二张单假设新的粉温为 66°F、种温为 67°F，得到可取的 62°F。两次外推都需要用下一锅的实测验证。[高温工况用水单](evidence/hot-kitchen.txt) · [调整后重算](evidence/revised-kitchen.txt) · [高温工况 JSON](evidence/hot-kitchen.json)

`--available` 填入可量取水温的下限和上限。程序取其与常压清水 0–100°C 或 32–212°F **开区间**的交集。相变端点单列，需核实相态；缺少供水读数时，程序只给相态与估算值。两种约束没有共同液态区间时，先核对水源与单位。这里按 1 atm 清水估算，相变点会随气压及溶质变化。

按同一个因子 K，固定原料条件后，出缸温度为 `(S + 水温 + K) / N`。三锅演练的可用供水若为 55–64°F，按中位因子可达 75–78°F。若允许分别按各锅因子重新选水温，这些区间的交集为约 76–76.67°F。当因子变化大于可取水温跨度，或区间只在无法取用的相变端点相接，交集为空。每次最终实际面温都要测量。[三锅反算示例](evidence/history-targets.txt)

机器可读报告的 `target_options.status` 为 `within`、`outside`、`no_liquid_supply` 或 `supply_not_entered`。`median_targets` 与 `all_factor_targets` 各给出 `limits` 和 `endpoint_included`；无交集或供水未知时相应字段为 `null`。纸面单用圆括号表示达不到的相变端点。

## 多锅演练与备份

```sh
python3 mixwater.py --book rehearsal.sqlite import examples/training.json
python3 mixwater.py --book rehearsal.sqlite plan house-white --unit F --room 74 --flour 72 --target 76 --available 60 68
python3 mixwater.py --book rehearsal.sqlite --json history house-white
python3 mixwater.py --book rehearsal.sqlite export > rehearsal-backup.json
python3 mixwater.py --book restored.sqlite import rehearsal-backup.json
python3 mixwater.py --book restored.sqlite list
```

三锅构造读数中有一锅用摄氏。因子为 20、27、24 Δ°F，中位数 24 Δ°F，算得水温区间 55–62°F。练习账的 `hand-white` 尚未有锅次，在该组运行计划会提示先测一锅。导出的 UTF-8 JSON 包含工艺、原始温标、原始读数、日期及备注。相同内容重复录入会保留一份。同一工艺内相同批号的内容有冲突会中止整次写入。需要订正原始读数时，保留原账，编辑一份导出副本，导入一个新的账簿并用 `history` 核对。所有命令都支持在子命令前指定 `--json`，输入错误返回状态 2。[演练数据](examples/training.json) · [实际用水单](evidence/training-ticket.txt)

## 从测量到用水区间

设直揉时 N = 3，有种时 N = 4。S 是室温、粉温和适用时种温的和。一锅的摩擦因子为 `N × 实测出缸温度 − S − 实际用水`。下一锅建议用水为 `N × 目标出缸温度 − S − 同工艺因子中位数`。区间的低端减去最大的历史因子，高端减去最小的历史因子。摩擦因子属于温差，24 Δ°F 等于 13.33 Δ°C。水温属于绝对温度，58°F 等于 14.44°C。

程序逐项核对室温、粉温、种温、目标出缸与建议水温是否落在该工艺历史观测的极值之间。只要一项超界，用水单就显示外推。各项均落在极值内时仍可能是全新的条件组合。样本范围描述已记录锅次，未来的误差和置信概率仍未知。单锅只能给一个因子。预发酵种占比、浸泡料、设备预热以及测温时机变化都会影响经验式的适用性。

## 资料、工艺和复验

公开参考账可用 `python3 mixwater.py --book published.sqlite import examples/published.json` 打开。它把两列教材校准算例和一锅作者报告的实测分别放在三个工艺下，未报道的设备、时间和面量标作未知。公开计划表的四因素题给定 26 Δ°F，算出 67°F。用另一个校准表的 28 Δ°F 回代相同计划条件，结果是 65°F。公开参考工艺保留原出处，现场实测请建自己的工艺。[资料对照和许可](references/notes.md) · [发布表读数](references/published-readings.json) · [独立工艺账](examples/published.json)

```sh
python3 evidence/v0.py
python3 -B verify.py
python3 -B verify_limits.py
```

[各阶段记录](evidence/stages.md) · [V0 原始输出](evidence/v0.txt) · [首轮端到端输出](evidence/v1.txt) · [V3 复验输出](evidence/v3.txt) · [审查记录](reviews/status.md)
