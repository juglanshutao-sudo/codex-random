# 并行复制代表位置调度 · V3 独立终验

独立复现评审人 `/root/repro_review`，批次 `20261202-f706594b80d9`。以下命令在冻结 V3 的临时副本中执行。环境为 Linux x86_64，CPython 3.12.14，数值与绘图工具分别为 NumPy 2.3.5、SciPy 1.17.0 和 Matplotlib 3.10.8。

```sh
dir=parallel-copy-floor--f706594b80d9--p03
mkdir -p "/tmp/f706-repro-final/$dir"
git archive "83fd7230ddd92b5ac7470ef77487344db61853bf:$dir" | tar -xf - -C "/tmp/f706-repro-final/$dir"
cd "/tmp/f706-repro-final/$dir"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/f706-review-mpl XDG_CACHE_HOME=/tmp/f706-review-cache
```

## 初审反例与全部证书

```sh
python -B copyfloor.py solve examples/double-fanout.json --distance
python -B copyfloor.py audit --out replay
diff -q replay/extended-summary.json evidence/v3/extended-summary.json
cmp replay/extended-cases.csv.gz evidence/v3/extended-cases.csv.gz
python -B -m unittest -q
```

对 V1 评审的双扇出目标 (b,a,a,e,d,d)，快照、贪心、代表位置调度实际生成 10/8/6 条，分别使用 4/1/0 个临时位置。整数 BFS 为 6，六个目的地都改变。V3 正确实现了初审指出的更短序列。所有规模的逐例 Gzip 和汇总 JSON 逐字节一致。13 项单测通过。由压缩 CSV 自行计数，共 50069 个不同规模目标，n=6 的 46656 行最短长度合计 238824；差 0、1、2 的行数分别是 20256、26040、360，与论文表格一致。

## 域外长度边界

在 128 寄存器上拼接 42 个带扇出的交换，再加 1 个纯交换。全部寄存器须改变，纯环令下界达到 129。新调度生成 129 条，贪心生成 171 条。单一 128 环两种方法都生成 129 条。以 11 个反复出现的入口值独立重放，上述各计划均得到所需终值。该宽度以可见终值与构造下界检查，完整 BFS 的枚举上限仍为 6。重复目标继续返回错误码 2。**接受**。原反例、增量调度与论文数字均已复现。

```sh
python - <<'PY'
from collections import Counter
from representatives import schedule
from moves import greedy
for goals in [[1,0,0,4,3,3],sum(([3*i+1,3*i,3*i] for i in range(42)),[])+[127,126],list(range(1,128))+[0]]:
    n=len(goals); inputs=[i%11 for i in range(n)]; wanted=[inputs[i] for i in goals]
    for name,method in [('representative',schedule),('greedy',greedy)]:
        moves=method(goals); start=inputs+[None]
        for dst,src in moves: start[dst]=start[src]
        print(n,name,len(moves),start[:n]==wanted,any(n in m for m in moves))
PY
python -B copyfloor.py solve examples/invalid-duplicate.json
```
