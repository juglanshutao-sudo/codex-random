# 逐时累计表分摊最终独立复验

**通过。** 复验人 `/root/verify_research_final` 在 Linux、Python 3.12.14 上重放了[复现评审](review-repro.md)、[方法评审](review-method.md)、[来源评审](review-sources.md)的主张及边界。首次复验发现的亚秒时区偏移问题已于最终提交通过独立复测。

| 版本 | 项目源码提交 | ledger.py SHA-256 |
|---|---|---|
| V1 | `da0ce4eb03909394051b41ba00da8d19fb136414` | `33e61e95f0d98e6c97fccd25ef48a3ef944b41ecdbff0fff63fa9b342fac9c7e` |
| 首次复验 | `8be6687c6076f4bf0b4100719773b54402800fe4` | `5e2dfbe2aa337f66f2935b2208e0d92a0e5edc620baea3ac9039c87851bef214` |
| 最终复验 | `c947be79d0df1f0580c3b6dd1676da70e9651337` | `696574498d8ea52bf4cae54d8a2f495a3d8f17392e247a7e854ca1f91177bc5f` |

两版 `experiment.py` 相同，SHA-256 为 `753535e0dbf9cc55cb9a3c43e6fc650730a754bec367b9ae59b7659f5c7fa4a1`。实测观测导入器 `taxi_study.py` 为 `9a01112671b969360cbc4c4e51be53c148d01175309da935c818a2502b4435c4`。

## 时间及累计读数

以 `git show "da0ce4e:$(basename "$PWD")/ledger.py" > "$d/v1.py"` 导出旧实现。用[方法评审](review-method.md)的完整 73 条历史夹具（起始 200，最后 539），两版均以 `python -B SCRIPT target.csv --training training.csv --output report.csv` 重跑，每次先向输出写入 `prior`。另按[复现评审](review-repro.md)构建两行整点 CSV，以 `python -B SCRIPT target.csv` 观察退出码、标准输出与错误。

| 夹具 | V1 | 首次复验 |
|---|---|---|
| 同刻目标 5 或 540，历史为 539 | 退出 0，分配 [20,0] | 两者退出 2，`inconsistent cumulative readings between training and target`，原报告保留 |
| 一小时后目标 538 | 退出 0，分配 [20] | 退出 2，原报告保留 |
| 同刻正确衔接 539 | 退出 0，分配 [20,0] | 同样退出 0，分配 [20,0] |
| UTC 秒小数 .0000009 | 退出 0，输出一个测量小时 | 退出 2，`timestamp precision exceeds the supported microsecond grid`，标准输出空 |
| UTC 秒小数 .0000000 | 退出 0，输出一个测量小时 | 同样退出 0 |

独立枚举容量 0–4、缺口长度 1–5、全部可行总量，按 `itertools.product(range(cap+1), repeat=n)` 分组得出每个坐标可取的最小最大值。175 个缺口的上下界、每行估计可行性和分段整数和全部匹配。

## 冻结研究与真实留出

```sh
d=$(mktemp -d)
python -B -m unittest -v
python -B ledger.py data/anchors.csv --training data/training.csv --max-per-hour 90 > "$d/example.csv"
python -B experiment.py > "$d/synthetic.json"
python -B taxi_study.py /workspace/prep/nyc_taxi.csv > "$d/taxi.json"
cmp "$d/example.csv" evidence/example.csv
cmp "$d/synthetic.json" evidence/synthetic.json
cmp "$d/taxi.json" evidence/taxi-holdout.json
sha256sum /workspace/prep/nyc_taxi.csv "$d/taxi.json"
```

单测实得 `Ran 9 tests ... OK`，三次 cmp 均退出 0。原始 NAB 文件 SHA-256 为 `d8fa6f7f0734bf5c8be12c52a94e20a82664c397d9dec4449156bd453d32856d`；六周留出输出为 `59172b268cbc61ad70d110b22e61f7904e3df569833962612f4f5cc1609558e0`。在原始 CSV 末尾加入一个换行，实得退出 2、标准输出空、`NAB input digest differs from the registered source`。

| 场景 | 均分 MAE | 历史日型 MAE | 日型胜出 / 12 | 跨遮挡的隐藏小时 | 最大残差 |
|---|---:|---:|---:|---:|---:|
| 稳定双峰 | 12.70801 | 2.33178 | 12 | 1935 | 0 |
| 峰值平移 | 12.19845 | 22.94057 | 0 | 1935 | 0 |
| 测试期转平 | 2.20879 | 14.29974 | 0 | 1935 | 0 |
| NYC 出租车 | 7856.53536 | 3838.62484 | 12 | 3889 | 0 |

观测源在当地 2014-07-01 至 08-12（不含）连续 2,016 个半小时，校准 672 小时，随后留出 336 小时。3,889 是十二次遮挡累计的分母。所有遮挡共享同一段真实乘客历史；样本不覆盖电力、制度改变或依赖负荷水平的漏读机制。README 明确了事前登记的方向、实现时确定的遮挡参数及比例分摊前例。

## 追加时间反例及判定

```sh
printf '%s\n' time,reading_ticks '2024-01-01T00:00:00+00:00:00.5,10' '2024-01-01T01:00Z,20' > "$d/offset.csv"
python -B ledger.py "$d/offset.csv"
printf '%s\n' time,reading_ticks '2024-01-01T00:00:00.500000+00:00:00.500000,10' '2024-01-01T01:00Z,20' > "$d/offset.csv"
python -B ledger.py "$d/offset.csv"
```

在 `8be6687` 上，第一例的 UTC 时刻比整点早半秒，程序却以状态 0 输出 `2024-01-01T00:00Z,...,10,measured`。第二例恰好落在 UTC 整点，却以状态 2 报 `timestamp is off the UTC hour grid`。两种情形均源于 Python 对零小时零分钟但含小数秒的时区偏移归一化。该版本的研究结果和 V1 评审例通过，完整 UTC 整点导入验收暂缓。

在最终提交 `c947be7` 上再次运行上述命令。第一例退出 2，报告 `timestamp is off the UTC hour grid`，第二例退出 0，输出始于 `2024-01-01T00:00Z` 的一小时实测 10。另验跨年的负半秒偏移、非零整数小时加半秒偏移与零尾数，均归位正确，分别退出 0；偏离整点一微秒的正负变体均退出 2。七个 CLI 夹具全部符合预期。最终 `python -B -m unittest -v` 实得 `Ran 10 tests ... OK`，三个 cmp 均退出 0，原评审夹具、175 个可行缺口和错误摘要输入也再次通过。当前可声明的边界是 Python 可表示的微秒精度，额外非零小数位会被明确拒绝。
