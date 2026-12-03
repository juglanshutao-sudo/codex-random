# 鱼龄比例换算簿 · Catch Age Key

把同一调查层的总体体长频数和读龄子样本合并，导出各龄的期望尾数。将 `bins.csv` 按 `status=unaged` 筛选，即可交接需要补读的体长档及其涉及的鱼数。适合在码头调查收尾时运行。

## 复现

在本目录用 Python 3.10 或以上运行，全程使用标准库。以下命令会在系统临时目录创建一份独立结果。

```bash
d=$(mktemp -d)
python3 v0_probe.py
python3 prepare_spot.py "$d/input"
python3 catch_age.py "$d/input/lengths.csv" "$d/input/ages.csv" "$d/spot"
cat "$d/spot/ages.csv" "$d/spot/balance.csv"
python3 catch_age.py examples/spec/lengths.csv examples/spec/ages.csv "$d/spec"
cat "$d/spec/bins.csv"
python3 -B -m unittest -v test_catch_age
```

真实资料运行结果见 [逐档年龄键](evidence/v1/spot/key.csv)、[年龄组成](evidence/v1/spot/ages.csv) 和 [总量平衡](evidence/v1/spot/balance.csv)。SpotVA2 的 403 尾中有 72 个年龄记录。0 至 4 龄的期望尾数分别为 11.7、261.1、56.3、66.8、7.1 尾。八个体长档都有读龄覆盖，合计恰为 403 尾。9 至不足 10 英寸档共有 87 尾，其中 10 尾读龄，2 龄占 2/10，对 2 龄贡献 17.4 尾。原始观测、教学删龄和分档方法见 [资料说明](METHOD.md)。

## 换成自己的资料

输入为 UTF-8 CSV，支持 BOM。两表都以调查层和体长档配对。调查层可编码港口、调查期、种群或其他设计分组。体长档是由调查方统一约定单位和边界的标签；两表的标签应完全一致。程序按标签排序。数值按非负整尾数录入，年龄为非负整数，支持 0 龄。

|输入文件|表头|每行含义|
|---|---|---|
|长度表|`stratum,length_bin,total`|该层该档的全部测长尾数，已包括送读龄的鱼|
|读龄表|`stratum,length_bin,age,read_count`|该层该档读出该年龄的尾数。每个层、档、年龄只能有一行|

同档已读总数必须小于等于总体。多船次、实验室批次等原始记录，应先按输入表头对应的键汇总。出现同键重复、负数、小数、空值、年龄有记录而长度表缺档时，命令会返回退出码 2 和错误原因。只有表头的读龄表合法。输出需指定新目录。

## 读表

|文件|核对内容|
|---|---|
|`key.csv`|每个有覆盖档、该层年龄类别的读龄分子 `read_count`、分母 `read_total`，条件概率、档总数、贡献期望。某年龄在已读档未出现时，计数为 0。完全未读档在 `bins.csv` 单列。|
|`bins.csv`|逐档核对 `total=assigned+unassigned`。有读龄为 `covered`；总体正数且读龄为零为 `unaged`；总体与读龄均为零为 `empty`。|
|`ages.csv`|该层各龄的分数形式 `expected_exact` 与便于分析的十进制 `expected_count`。在电子表格里将精确分数字段导入为文本。|
|`balance.csv`|各层总体、其中已读龄尾数、已分配和未分配尾数、覆盖率；后续补读完成后可用来核销。|

`prop_among_covered` 使用本层有年龄键的总体尾数作分母。`assigned_share_of_total` 使用该层完整总体作分母，其各龄和等于覆盖率。分母为零时比例留空。层内年龄类别来自读龄表中出现的年龄标签，包括明确录入的零计数。全层没有任何年龄标签时，组成表没有该层的年龄行，平衡表仍列出全部未分配质量。期望数可以有小数。分数运算用于精确求和，十进制栏最多 16 位有效数字。

合成验收样本中，1、2 龄分别分配 35 和 75 尾，另有一档 7 尾待补读。1 龄在已覆盖部分占 35/110，对全批已分配的份额是 35/117。详见 [逐档交接表](evidence/v1/spec/bins.csv)。

阶段记录见 [HISTORY](HISTORY.md)，独立评审状态见 [REVIEW](REVIEW.md)。
