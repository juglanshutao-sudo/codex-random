# P04 独立复现与反例评审 R

评审任务为 `/root/research_r`，作者为 `/root/p04`。受审提交为 `f0818702796f108335857c533053dcf90e59d796`。核验以该提交的 Git blob 重建隔离副本，环境为 Linux x86_64、CPython 3.12.14。

## 重跑结果

在受审版本项目目录执行下列命令。三项单元测试通过；验证脚本报告 432 条观测、36 对样本全部通过重放。重跑整个默认基准后，长度 256 的九个等长样本的峰值比例为 22.335 至 23.972，全部高于事前阈值 4。种子 23 的 4→64 词输入在全矩阵和分治两边分别占 7,280 和 8,056 字节，复现了短输入反例。36 对样本本次时间中位数比为 1.88 至 2.68，时钟值随环境负载变化。

```sh
./verify.sh
python3 benchmark.py run > /tmp/p04-r-raw.csv
python3 benchmark.py summary /tmp/p04-r-raw.csv > /tmp/p04-r-summary.csv
```

## 独立真值与构造

使用 Myers 位向量计算单位编辑距离，独立剔除每条脚本两列中的空位再比对原始两序列。没有借用被评项目的代价、重放或滚动行函数。以 `random.Random(91447)` 逐次从 0–45 独立抽两端长度，用 `rng.choices` 有放回抽取词表 `["猫","x","e\u0301","é","👩🏽‍💻"]` 组成 1,200 对。另加双空、两侧各自为空、400 对 11 个相同词、单词对 512 词、450 对 450 全部不同的 6 例。在 2,412 份路径中，错误代价、双空列和错误消费均为 0；325 对输入获得相异但均最优的脚本。下面的 oracle 对任意两份词数组可独立运行，另对每个脚本要求两侧过滤空位后的序列各等于输入、逐列差异总数等于其输出。

```python
def distance(a, b):
    if not a:
        return len(b)
    masks = {}
    for i, x in enumerate(a):
        masks[x] = masks.get(x, 0) | (1 << i)
    pv, mv, score, high = -1, 0, len(a), 1 << (len(a)-1)
    for y in b:
        eq = masks.get(y, 0)
        xv = eq | mv
        h = (((eq & pv) + pv) ^ pv) | eq
        ph, mh = mv | ~(h | pv), pv & h
        score += bool(ph & high) - bool(mh & high)
        ph = (ph << 1) | 1
        pv, mv = (mh << 1) | ~(xv | ph), ph & xv
    return score
```

判定为 **在声明范围内获得支持**。未发现需要作者修正的实质错误。本次核对的是空白分词、单位编辑代价和单次 Python 分配峰值。路径不唯一和瘦长反例都得到独立重现。
