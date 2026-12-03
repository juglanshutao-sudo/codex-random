# P15 方法与实现独立初评

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。冻结提交 `1cf82a43e4ae43cc4bc8b6ddd03d7dfecf546634`。Linux x86_64 6.18.64，Python 3.12.14。按 `git ls-tree -r` 的路径及 blob 哈希逐个用 `git hash-object` 核实后复制到独立临时目录。以下命令从项目副本执行。 项目树 `858d29b6a0586345cb74f6a8363614bdcee110fb`。

## 主研究复跑

```sh
python -B verify.py
python -B clock.py examples/hot.json --json > hot.json
cmp hot.json evidence/hot-trace.json
python -B tickcheck.py examples/hot.json hot.json
python -B evidence/sweep.py > rebuilt.csv
cmp rebuilt.csv evidence/arrival-sweep.csv
```

11 项测试通过。逐拍复核器从头执行了 6 项请求的两种调度，JSON 与 20 行独立重建的扫描表均与归档逐字节相同。A1 于第 3 拍到达时可以命中 A，第 4 拍到达时 B0 的 PRE 已开始，A1 须等到第 8 拍。扫描对同一 arrival 使用相同请求与命令成本，两种策略均无抢占。闭合输入的竞争对比公平。

对 `Random(9316)` 另生成 1400 组配对负载。每组请求数在 1–12 均匀抽取，到达时刻在 0–39 独立抽取，行标签在 ABCDE 五者中均匀抽取，PRE、ACT、RD 各自从 1–6 抽取成本。独立逐服务重新构造候选集，以 (到达时刻,原输入下标) 排序并决定最老命中或最老请求。自行生成每个 PRE/ACT/RD 的操作数及时间；验证每次派发时所有被越过 ID 的顺序、开始/完成时钟与等待/响应。两策略共 17932 条请求记录、41894 条命令全部吻合。对任一有 n 项、H 次命中的闭合轨迹，还核对 `busy=n·RD+(n−H)·ACT+(n−H−1)·PRE` 与 `finish=idle+busy`。逐拍复核器也接受了这些正常轨迹。未发现主调度实现与题设冲突。

## 额外可复验的边界

默认成本；ID 依次 q0 至 q5，行/到达依次为 A@0、C@1、A@1、B@4、C@6、C@21。可用以下代码写入 late.json，再以通常的 clock.py、tickcheck.py 两条命令复验。

```python
import json
from pathlib import Path
arrivals = (0, 1, 1, 4, 6, 21)
requests = [dict(id=f'q{i}', row=r, arrival=t)
            for i, (r,t) in enumerate(zip('ACABCC', arrivals))]
Path('late.json').write_text(json.dumps(dict(costs=dict(ACT=2, PRE=2, RD=1),
                                            requests=requests)))
```

| 策略 | 命中 | 命令数 | 忙时 | 空闲 | 最后完成 |
|---|---:|---:|---:|---:|---:|
| FIFO | 1 | 15 | 24 | 0 | 24 |
| 命中优先 | 2 | 13 | 20 | 6 | 26 |

命中优先在 t=15 做完 B，末次 C 在 t=21 才到且须换行。FIFO 到 t=23 仍在处理前一项 C，末次 C 可以直接命中。即使命中确实增加、总忙时确实减少，这一公平样本的末次完成仍延后两拍。原热点示例的定量结论成立。若要扩展「哪一种成本真正减少」的解释，建议明确区分忙时、空闲与完工，并把该时序或等价最小例纳入。该建议不涉及真实多银行控制器的预测。
