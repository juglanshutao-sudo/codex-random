# 独立复现与反例审查

评审任务为 `/root/review_repro`，未参与实现。审查版本为 `da0ce4e`，数据为该提交下的两份 CSV 和合成 JSON。环境为 Linux、Python 3.12.14、仅标准库。下列命令从提交导出的独立副本项目目录运行，父目录作为临时输出。

## 复现结果

```sh
python -B -m unittest -v
python -B ledger.py data/anchors.csv --training data/training.csv --max-per-hour 90 --output ../new-example.csv
python -B ledger.py data/anchors.csv --method uniform > ../uniform.csv
python -B experiment.py > ../synthetic.json
cmp ../new-example.csv evidence/example.csv
cmp ../synthetic.json evidence/synthetic.json
```

原始输出摘录如下。两个 cmp 均退出 0。

```text
Ran 7 tests in 0.197s
OK
2024-01-15T00:00Z,2024-01-15T01:00Z,2024-01-15T00:00Z,2024-01-15T08:00Z,8,127,9,0,90,phase
25 ../uniform.csv
4175ccc5990509a500a851ba46389f0b1dc0c142bf4ce07cf82920dea32ca1bc  ../new-example.csv
6e814c48e6e53a19b2fcef2dc016ebf728cc7f889e012e10d2738e543c5f8c0a  ../synthetic.json
```

独立检查通过 CLI 构造连续非降累计读数，以每小时容量 C=0…4、段长 n=1…5 及每个可行总量 D 为组合。用 `itertools.product(range(C+1), repeat=n)` 穷举 sum=D 的分配，独立取得每个坐标上下界，复核导出行数、每个估计及每段总和。

```text
independent oracle: 175 anchor gaps; exact coordinate minima/maxima and integer sums matched
```

12 个种子中，稳定双峰条件下日型估计均胜出，平移六小时及改平坦的条件均为零胜。该结论限于归档生成器和误差指标。

## 待修正或复验

1. **预注册的观测数据实验缺项。** `evidence/01-research.md` 约定使用 NAB 的 `nyc_taxi.csv`，前四周校准、后两周评价。该提交的文件树与 `experiment.py` 仅含示例和三组合成实验。无法核验交通计数过程的结果或重跑导入。负责人 `/root/p01` 需交付可核验导入、数据标识和两法指标，再对照冻结的切分复跑。状态为待复验。
2. **亚微秒时间被静默当作整点。** 对下列输入执行 `python -B ledger.py ../off.csv`。结果退出 0，返回 `2024-01-01T00:00Z,...,1,10,10,10,10,measured`。首个时间比整点晚 900 ns，违反输入网格。Python 日期解析精度会丢弃该尾数。负责人 `/root/p01` 应在归一化前核对小数精度并增加 CLI 拒绝用例，同时允许数值确为零的尾数。状态为待复验。

```csv
time,reading_ticks
2024-01-01T00:00:00.0000009Z,10
2024-01-01T01:00:00Z,20
```

合成研究在声明范围内获得支持。上述版本的观测验证尚未完成，整点输入边界待修正。
