# 方法与实现独立评审 · V1

评审人 `/root/review_method`，修正负责人 `/root/p03`。核对提交 `2cb36b6` 的 `commit_window.py`、`experiment.py`、`check.py`，对应 SHA-256 如下，环境为 Python 3.12.14。

```text
5ee61619307667fbf09b90e20cd04823a9ad6488726770f7ccc6ba589894673f  commit_window.py
451492b5838fa14056f19bc5a533e596c94d593b9cddaca18bdbc07a813ec7eb  experiment.py
8b2944cf5725fd97dd59910e5ab3321318e94930643731daf5de81e5b0d963b7  check.py
```

在项目目录运行 `python -B check.py`，得到 72 个参数格点、7,934 个批次、18,432 个确认、17 个同时改善及 6 个逆序见证。九个输入/输出复产后字节一致。代码以同一输入、成本及容量比较 eager 与 deadline，所有批内请求以确认时刻计费。最近秩 p99 对 256 个样本取从大到小第三项。所有结果为有限、确定性模拟，无需训练集，也没有真实设备校准、随机重复试验或独立外部负载。

## M1 · 关闭时刻改变尾批，影响改善格点数量

复验沿用相同的到达周期、每单记录模式及预注册的全部成本策略，只改变每条迹线的截断事务数。每种形状仍以 `N × gap` 作为关闭时间。以下命令在项目目录运行。

```sh
python -B - <<'PY'
from experiment import COSTS, POLICIES, PER_RECORD, RECORD_PATTERN, Request, replay, summary, paired_tests
for n in (128,255,256,257,512,1024):
    matrix=[]
    for shape,gap in (('smooth',50),('burst8',50),('sparse',2000),('overload',8)):
        tr=[Request(str(i), i//8*400+i%8*3 if shape=='burst8' else i*gap,
                    RECORD_PATTERN[i%8]) for i in range(n)]
        for cost in COSTS:
            for pol in POLICIES:
                b,c=replay(tr,pol,cost,PER_RECORD,n*gap)
                matrix.append(dict(trace=shape, setup_us=cost, policy=pol.label, **summary(b,c)))
    res=paired_tests(matrix)
    print(n,len(res['h1_joint_improvements']),len(res['h2_p99_order_reversals']))
PY
```

| N | p99 与刷盘次数同时改善 | p99 排序逆转 |
|---:|---:|---:|
|128|18|6|
|255|15|9|
|256|17|6|
|257|7|6|
|512|17|5|
|1024|17|5|

在全部检查的长度上，存在性假设仍成立。一次多放入一个事务，就可令满足双严格不等式的格点由 17 降至 7。建议将这一效应与原 256 项矩阵并列，明确截止位置随 N 同时改变；读者可以区分稳定的存在性结论与精确格点数。

## M2 · 自定义重放覆写同名输入，且下一次无法重放

```sh
d=$(mktemp -d)
printf 'request_id,arrival_us,records\na,0,1\n' > "$d/batches.csv"
python -B commit_window.py "$d/batches.csv" --close-us 10 --out "$d"
head -n 1 "$d/batches.csv"
python -B commit_window.py "$d/batches.csv" --close-us 10 --out "$d"
```

首条重放退出 0，输入首行变为 `batch,first_request,last_request,size,records,trigger,eligible_us,start_us,ack_us,queued_before_dispatch`；第二次退出 2，提示 `trace needs columns request_id, arrival_us, records`。输出目标与输入冲突会损坏真实 CSV 证据。在写第一份产物前检查 source 与三个目标的文件身份，兼顾符号链接及硬链接；拒绝时保留原文件并测试可复现性。

**V1 判定**　两项存在性假设在当前模拟范围内获得支持。M2 待修正，M1 建议补充分组与适用边界，交由独立评审复验。
