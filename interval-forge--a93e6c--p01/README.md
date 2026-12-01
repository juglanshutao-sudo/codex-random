# Interval Forge

给定两张时间区间表，找出每个相交的记录对及共同的时间段。用同一份输入比较按起点二分的索引和端点扫描，观察找出相同结果各需访问多少候选。

## 运行

要求 Python 3.10 或更新版本，仅用标准库。下列命令在项目目录执行。样例为合成的告警和发布窗口，统一用整数刻度。右端点不包含在区间中。

```sh
python3 forge.py join examples/alerts.csv examples/releases.csv
python3 forge.py join --plan index examples/alerts.csv examples/releases.csv
python3 forge.py compare examples/alerts.csv examples/releases.csv
python3 forge.py generate tails left --seed 19 --size 256 > /tmp/forge-left.csv
python3 forge.py generate tails right --seed 19 --size 256 > /tmp/forge-right.csv
python3 forge.py compare /tmp/forge-left.csv /tmp/forge-right.csv
python3 forge.py study
python3 verify.py
```

输入标题为 `id,start,end`，ID 在同侧唯一，两个整数端点使用同一单位。支持 UTF-8 CSV 引号、负时间、无数据行的表和不同 ID 的重复区间。终点小于起点时 CLI 报出文件与行号。等长零区间合法，连接贡献 0 行。顺序随物理计划变化，输出的身份和重数由左右 ID 决定。以下是默认计划在样例上的标准输出，标准错误另行给出指标。

```csv
left_id,right_id,start,end
a,p,1,2
b,q,2,3
c,q,2,3
```

## 研究结果

每侧 256 条，种子 7，K 表示实际输出数。扫描需先排序 1,024 个端点事件，活动峰值是某一刻左右活动区间的合计。起点索引另需排序右表并用二分定位；下表的候选数只统计逐对访问。

| 输入形状 | K | 起点索引候选 | 端点扫描候选 | 扫描活动峰值 |
|---|---:|---:|---:|---:|
| 格内交叠、格间分离 | 256 | 32,896 | 256 | 2 |
| 共同覆盖时刻 0 | 65,536 | 65,536 | 65,536 | 512 |
| 每八条一条长区间 | 8,456 | 36,677 | 8,456 | 67 |
| 八团聚集 | 5,393 | 36,775 | 5,393 | 42 |

稀疏样本出现 128.5 倍的候选访问差距。对第 i 个左窗口，起点索引还会检查它之前已经过期的所有右窗口。扫描在右窗口到期时将其删除，避免这部分访问。密集样本必须输出 N² 个配对，任何逐对物化的计划都需承担这个输出成本。长尾样本在三个种子上的活动峰值为 65–68。全部 12 组都通过独立双循环的逐项重数核对，三个预注册判断在三个种子上均成立。[冻结的条件和证据来源](docs/protocol.md) · [逐组原始计量](evidence/study.json)

反例也可由两个不交叠的 20 行区间表构造。右表全部在左表之后，起点索引的候选量为 0；交换左右表后，两个计划仍返回空集，起点索引却要检查 400 对。两种情况下表大小、输出数相同。这个回归用例在验收时运行。[测试](tests/test_forge.py)

## 如何读指标

- `candidate_pairs` 计入索引实际检查的右区间，或扫描枚举的对侧活动区间。 `emitted_pairs` 为输出对数。
- `binary_comparisons` 单计索引查找中的起点比较，`index_entries` 为有效右记录数。排序内的键比较没有计入。
- `endpoint_events` 单计访问的非空区间起止事件，`peak_active` 为左右活动表的合计最大条数。事件数组另占 O(L+R) 空间，此峰值不能当作进程内存。
- `join` 保留输入和工作结构，在配对处逐条写 CSV。`compare` 与 `study` 完整枚举独立暴力参考并保存配对重数，适合小样本验收，时间上界含 L×R 且空间含 K。配对摘要按四元组与重数规范排序后计算 SHA-256。

## 实验边界

这是单进程内存算子实验，采用合成时间轴。候选量能解释冗余访问，无法推出吞吐倍数。预建区间树、前向扫描和数据库优化器可能有不同成本。本实验没有测量生产系统延迟。V0 保留整数刻度展开的小型独立实测，V1 的公开入口和证据可用一条命令回放。采集环境为 CPython 3.12.14、Linux x86_64。[V0 小试](evidence/v0.py) · [样例回读](evidence/v1-pairs.csv)
