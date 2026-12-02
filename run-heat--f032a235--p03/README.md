# Run Heat · 热点查询值得优先压实吗？

给存储引擎研究者的可回放实验。输入一条 PUT／DELETE／GET 轨迹，选择文件合并策略，逐条核验返回值；结束时清偿压实债务，再比较写出的总字节和负查尾部探测数。可以追到某个合并究竟读写了哪些文件，以及是否保住了删除记录。

**预先设定的联合假设被反驳。** 20 个热点迁移种子上，heat 相对最小重叠字节比例的负查 p95 平均下降 42.98%，但写放大升高 3.71%。均匀乱序写入时写放大升高 11.58%，超出 5% 上限。去掉热度的均匀权重策略在热点族反而得到更低的平均负查 p95（3.45 对 3.80）。主网格只有无 Bloom 的模拟文件探测及定宽字节成本。[逐族结果与区间](results/summary.md) · [240 行原始结果](results/grid.csv)

## 第一次回放

在本目录下使用 Python 3.10+ 标准库。实际运行环境为 Linux、CPython 3.12.14。命令不需联网。

```sh
python -B run_heat.py replay examples/drift.csv --policy heat --rows 4 --audit /tmp/run-heat-audit.jsonl
python -B -m unittest discover -s tests -v
```

此 384 事件示例特意缩小文件，便于手查。149 次变更、5 次命中、230 次返回空，清尾后剩余 94 个键。第 256 个事件后的一个合并读取文件 25 及相交文件 34 共 192 字节，产生 96 字节，淘汰 4 个旧版本。最终写放大 3.261745，负查 p95 为 1 个文件。[示例输入](examples/drift.csv) · [完整合并及 GET 日志](examples/drift.audit.jsonl) · [完整输出](examples/drift.result.json)

### 读入自己的轨迹

CSV 头为 `op,key,value`。键和值为十进制 uint32；GET 和 DELETE 的第三列留空。示例中第二次 GET 看到已删除的键。事件位置充当递增版本；点查只看当前最新版本。空文件需保留表头，没有对应样本的分位数或写放大显示为 JSON null。

```csv
op,key,value
PUT,2,0
GET,2,
DELETE,2,
GET,2,
```

`--rows` 控制内存表不同键数及输出文件最大记录数，默认 64。`--grant` 控制每 128 个事件允许的后台输入字节数，默认 16384，0 用于将全部工作推迟到清尾。导出的 JSONL 包含 pick、flush、merge、get、canonical 记录。online 是有预算的回放期，drain 是强制清偿；canonical 记录最终统一布局的额外读取与写入。内存表更新的折叠计入用户输入与 flush 差额，obsolete 统计文件合并实际剔除的旧版本。

## 重跑主实验与反例

```sh
python -B run_heat.py experiment --jobs 3 --out /tmp/run-heat-grid.csv
cmp /tmp/run-heat-grid.csv results/grid.csv
python -B report.py /tmp/run-heat-grid.csv

python -B run_heat.py generate drift --seed 114 --events 50000 --out /tmp/run-heat-seed114.csv
python -B run_heat.py replay /tmp/run-heat-seed114.csv --policy overlap
python -B run_heat.py replay /tmp/run-heat-seed114.csv --policy heat
```

完整网格打印 `240 paired runs saved to /tmp/run-heat-grid.csv`。热点种子 114 的 WA 从约 5.844 升至 6.414。另一个可复现的失败条件为 uniform 种子 105，约从 11.58 升至 15.24。若要快速熟悉命令，可用 `experiment --seeds 1 --events 3000` 指定输出 CSV；正式报告器会核对协议规定的种子与样本数。

| 文件 | 用途 |
| --- | --- |
| [docs/protocol.md](docs/protocol.md) | 已固定的三个负载族、四个选择规则、判据、计量以及三个研究参照 |
| [engine.py](engine.py) | 版本、L0 重叠、两层有序文件、选择与合并、墓碑回收、最终规范化 |
| [replay.py](replay.py) | 合成数据、输入校验、种子轨迹指纹、逐 GET 字典核验及统计 |
| [run_heat.py](run_heat.py) 和 [report.py](report.py) | 数据交换、原子导出、配对实验、门槛判定与可复算报告 |
| [docs/iterations.md](docs/iterations.md) | 分轮变化、验证和剩余研究问题 |

## 解释测量值

每个文件有最小／最大键。区间以外的查询跳过；内存未命中时，模拟器比较每个可能命中的文件中该键的版本，以处理 L0 按任意顺序下推的情况。找到墓碑仍可能需要检查其他文件；这里未实现生产引擎的版本上界短路或快照。每条磁盘变更（含删除）按固定 24 字节计，不模拟压缩、WAL、操作系统页缓存、并发、设备延迟或持久化故障。完整处理的价值在于用相同字节额度、相同版本语义及共同清尾过程审计策略差异。统计单位与生产引擎的延迟、底层物理写入不同。[协议与参照差距](docs/protocol.md)

代码、合成生成器和输出由 P03 项目负责人编写、运行，使用 Python 标准库、unittest 及测试驱动和完成前核验流程。外部论文和项目文档仅作为方法参照，未收入第三方数据、代码或图像。本目录原创代码与数据按 [MIT 许可](LICENSE) 提供。

## 哪些改善来自查询热度？

热点族中，只按重叠几何打分的 cold 相对 overlap 已将负查 p95 降低 48.45%。再用近期负查替换均匀键权重，配对平均 p95 上升 12.08%（8 个种子上升、11 平、1 下降），写放大略降 0.36%。在均匀族，heat 相对 cold 的写放大下降 6.16%，但负查 p95 上升 5.83%。相对于 overlap 的读探测降幅无法单独归因于查询历史。[按种子、指标和比较对象的 360 个差值](results/ablation.csv) · [消融汇总](results/ablation.md)

在 drift 种子 100，两策略在事件 1792 后首次作出不同选择。两个候选均需 3,072 字节；文件 16 的交集覆盖 1,151 个整数键，文件 3 的交集覆盖 959 个。窗口最近 217 次负查中，各自都只有 12 次落入交集。cold 选文件 16，heat 同分后选较早创建的文件 3。该种子最终负查 p95 分别为 3 和 4。这个共同状态展示了有限窗口如何使不同候选同分；单个决策不能量化它对整条轨迹的因果贡献。[决策快照](results/decision.json)

运行 `python -B ablation.py results/grid.csv /tmp` 从主网格和种子生成器重建次要消融的 CSV、摘要和共同状态。此次分析回应独立方法、文献评审，采用相同主数据。

## 加入文件级 Bloom 过滤器后，热点优势还剩多少？

在三个合成族各取 6 个种子，每条 20,000 次操作，四种策略逐一重放完全相同的轨迹。热点族中，heat 相对 overlap 每个种子的负查 p95 平均少探测 2.33 个文件（关闭）、1.50 个文件（4 位/键）、0.33 个文件（10 位/键）。在 10 位预算下，只有 2/6 个种子仍严格改善，另外 4 个持平。与此同时，均匀族在 10 位下四策略的 p95 均为 1。这里的重复单位是种子，窗口比主网格短；两个网格的无过滤器对照分别报告。[附加协议](docs/bloom-protocol.md) · [四策略、三种位图预算汇总](results/bloom.md) · [全部 216 次回放](results/bloom.csv)

每个不可变文件的位图写入所有实际键，包括墓碑。查询任一对应位为零即可跳过文件；各位均置位时才访问文件取得版本。两种非零预算各检查 2,676,677 个范围内候选，4 位和 10 位的缺键文件假阳性率分别为 14.83%、0.94%。两个预算都保持相同的真实文件键命中数和逻辑结果。每组写放大只计数据记录，位图累计构建字节另列，未测过滤器 CPU 或设备 I/O。

```sh
python -B run_heat.py replay examples/drift.csv --rows 4 --bloom-bits 10
python -B bloom_study.py --jobs 3 --out /tmp/run-heat-bloom
cmp results/bloom.csv /tmp/run-heat-bloom/bloom.csv
cmp results/bloom.md /tmp/run-heat-bloom/bloom.md
sh verify.sh
```

第一条命令对 24 个文件候选排除 16 个，8 个真实存在，0 个假阳性；最终 94 个可见键，负查 p95 为 0。参数接受 0–32 的整数，0 为默认关闭。[位图源码](bloom.py) · [敏感性实验脚本](bloom_study.py)
