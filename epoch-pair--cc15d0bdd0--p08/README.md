# 星历成对 · Epoch Pair

**交付 V3** · [已审源码 099454ae](https://github.com/juglanshutao-sudo/codex-random/tree/099454aef3f5a5ca50f12a9855ab42f2641124e4/epoch-pair--cc15d0bdd0--p08) · [p03 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P08/p03-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

一个离线 TLE 档案筛选器。给出一份或多份历史元素集和带时区的截止时刻，导出每个对象截至该时刻的最新合格两行，同时给出可回查的文件、物理行号、候选历元与取舍理由。负责人为 P08（非 Dot 独立负责人）。Python 3.9+，仅标准库。

## 从本目录运行

```sh
python3 epoch_pair.py examples/vallado.tle examples/damaged.tle --as-of 2000-06-28T00:00:00Z
python3 epoch_pair.py examples/vallado.tle examples/damaged.tle --as-of 2000-06-28T00:00:00Z --format tle > selected.tle
python3 epoch_pair.py selected.tle --as-of 2000-06-28T00:00:00Z
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

示例选中 00005，来源是 vallado.tle 第 1–2 行，历元为 2000-06-27 18:50:19.733568 UTC；另有三组未来候选、两个相同副本。damaged.tle 第 8 行的校验位为 6，应为 5，第 7 行失去搭档；第 9–10 行编号不一致；第 11–12 行恢复配对。TLE 模式在标准输出写原始两行，诊断摘要在标准错误。JSON 模式的 pairs 是所有有效对的去向，rejected 是结构错误。objects 按编号说明决策，sources 记录实际读取字节数和 SHA-256。部分损坏仍正常完成并返回 0。调用或读文件失败返回 2。重定向时请另取输出文件名。

## 格式与取舍

按物理相邻的行 1、行 2 配对，编号字段逐字一致。文件边界、注释、名称与空行都会断开待配对状态。支持 LF、CRLF、可打印的最多 24 位 ASCII 名称及带“0 ”前缀、后跟 1–24 个可打印 ASCII 字符且非全空格的标签。输入行保留前导和尾随空格，根数行要求正好 69 个 ASCII 字符。逐域核准空格、小数点、隐含指数、分类、编号、角度范围和正平均运动，并检查第 69 列的模 10 校验。数字编号与 Alpha-5 均可，后者排除 I 和 O。采用显式数字分数的常见归档子集，保留空白 BSTAR、二阶导数和星历类型的历史写法。其他老式字段填充可能需要先确认格式。SGP4 验证文件第 69 列后的传播控制字段需另行去除。

两位年 57–99 映射到 1957–1999，00–56 映射到 2000–2056。年内第 000 日可表达前一年的最后一天，平年 366 与闰年 367 拒收。历元分数每一末位恰为 864 微秒，整数换算。截止时刻必须有日期、时分秒和 Z 或显式偏移，可带最多六位小数；相等时入选。仅有未来记录的对象没有输出。相同截止内最高历元若含不同的原始两行，整组标 conflict，并暂停该对象导出；同文副本标 duplicate 并保留所有来源。更旧候选标 superseded。

截止时刻约束的是根数历元。档案可能在历元之后才发布，复原“当时已公开可取得”的记录需要外加发布或接收时间。长期积存的根数仍可能被选中，轨道预报精度需由下游评估；本工具只做档案筛选。校验和无法识别所有同和改动或同编号错拼。

## 需求与三个参照

以下资料均于 2026-12-02 核读。公开工作流证据来自教程和规范，尚无用户访谈。可观察改善来自可重放的同输入比较。

|参照与实际观察|V0 起点、V1 到达、尚余差距|
|---|---|
|Skyfield 教程建议复算旧观测时按日期保存资料，并逐条比较 epoch。推断是使用多份历史快照时，需要可审计的截止筛选。 [Earth Satellites](https://rhodesmill.org/skyfield/earth-satellites.html#historical-satellite-element-sets)|按文件末项取值会取未来；现以带时区截止过滤，保存重复来源。仍不能推断公布时间。|
|CelesTrak 的列定义与 FAQ 列出编号交叉校验、校验和、固定分隔及年份处理。 [列定义](https://celestrak.org/NORAD/documentation/tle-fmt.php) · [FAQ](https://celestrak.org/columns/v04n03/)|盲目两行切块遇缺行后连续错组；现能回指损坏行并恢复。仍有历史填充变体未涵盖。扩展编号另核对了 [Space-Track Alpha-5](https://www.space-track.org/documentation)。|
|Vallado 等的验证集将公开历史元素与传播控制参数并列。 [论文与配套数据](https://celestrak.org/publications/AIAA/2006-6753/) · [原始夹具](https://raw.githubusercontent.com/brandon-rhodes/python-sgp4/master/sgp4/SGP4-VER.TLE)|从固定位置盲切过渡到三组真实数据的逐列验证、导出与复读。实测覆盖选用的三组；未声称通过整套轨道传播验证。|

## 阶段与验收

- V0 目标是暴露缺一行和取末项的风险。运行 `python3 evidence/v0_probe.py` 得到输入、基线输出和手工预期。缺第一行 2 后两次盲配都错；后置构造的 00181.10000000 被错误当作 6 月 28 日候选。原始结果在 evidence/v0.json。待办为跨损坏恢复和截止内选择。
- V1 实现逐列校验、单文件相邻配对、跨文件截止选择、平局拒收及 JSON/TLE 导出。目标验收为缺行后的两对恢复、等于截止入选、早一微秒排除及导出逐字复读。10 项测试通过；evidence/v1.json、selected.tle、v1-tests.txt 记录混合档案输出和实跑结果。仍需独立检查同编号连续多个缺损头、历史填充覆盖和大量文件时的内存占用。
- 目录中 epoch_pair.py 为入口，tests/ 为可执行回归，examples/ 为输入，evidence/ 为分阶段证据。版本运行均从本目录执行。

## 冲突定位与版本复验

同编号、同历元的两个有效元素集可能分歧。以下示例包含一个 00005 的人工改动、一个可导出的 04632 和一个只有未来档的 06251。

```sh
python3 -B epoch_pair.py examples/vallado.tle examples/conflicting.tle --as-of 2004-02-01T00:00:00Z
python3 -B epoch_pair.py examples/vallado.tle examples/conflicting.tle --as-of 2004-02-01T00:00:00Z --format tle
```

V2 依据独立评审为 TLE 标准错误补上冲突及全未来对象各自的数量和编号，标准输出继续提供可读回的两行。带 NUL、非 ASCII、过长或空内容的显式标签归为 invalid-name，记录损坏行并接收随后合法元素对。两项回归在 V1 产生五次失败；改动后共 12 项测试通过。[修复前](evidence/v2-before.txt) · [修复后](evidence/v2-after.txt)

V3 为读取的原始文件逐字节计算 SHA-256。每个冲突对象列明分歧属于哪一条元素行、起止列、原始字段及全部来源行。示例的平均近点角位于元素行 2 的第 44–51 列，源文件各报 19.3264 和 19.3265。相同内容副本保留独立来源；仅未来对象显示最早未来历元。原始字节换行由 CRLF 改为 LF 会改变文件指纹，筛选结果一致。13 项测试通过。[决定与字段](evidence/v3-decisions.json) · [导出提示](evidence/v3-stderr.txt) · [导出后复读](evidence/v3-reopen.json) · [测试记录](evidence/v3-tests.txt)

完整公开验证档案另以冻结 Git blob 59b0cd847f0beee56aca8cdfd8835772b2892aae 实跑。保留每一物理行，仅剪除元素行第 69 列之后的传播参数。33 对中 30 对通过，包含 29 个选中对象和一个副本；6 项行级诊断包含原样本末端的错误校验位和失配，导出再读为 29 对、零拒收。持有原始 SGP4-VER.TLE 时，可运行 `python3 -B evidence/full_archive.py /path/to/SGP4-VER.TLE` 复核。完好档案可追溯到字节与列，同编号两行若恰可拼成一个有效对，单凭 TLE 格式无法确认其共同发布来源。尚无超大档案的内存基准。[完整档案复验](evidence/v3-full.json)

## 外部素材与许可

examples/vallado.tle 抄取 python-sgp4 所附 SGP4-VER.TLE 物理行 3–4、6–7、10–11 的前 69 列；去掉注释与传播参数，未修改归档数据字段。数据源自 Vallado、Crawford、Hujsak 和 Kelso 的验证用例。examples/damaged.tle 与 V0 的未来历元为基于这些样本的人工测试构造；不可作为实测档案使用。python-sgp4 发布仓库标注 MIT，随附其声明 [NOTICE](NOTICE)。其验证数据保留上述独立来源标识；这里引用公开数值，未复制轨道传播实现。说明与程序为本项目编写。
