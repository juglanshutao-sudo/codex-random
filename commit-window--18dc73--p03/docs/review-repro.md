# 独立复现与反例审查

评审任务为 `/root/review_repro`，未参与实现。审查版本 `2cb36b6`，输入为该提交四条实验轨迹及手算例。在独立副本的项目目录使用 Linux、Python 3.12.14 标准库。

```sh
python -B check.py
python -B experiment.py --out ../reproduced
python -B commit_window.py data/hand.csv --policy deadline --capacity 4 --window-us 60 --setup-us 100 --per-record-us 10 --close-us 1000 --out ../hand
diff -rq evidence/hand ../hand
```

```text
72 policies × trace × cost cells, 7934 batches, 18432 confirmations; H1: 17 witnesses, H2: 6 reversals
Audited 72 cells, 18432 confirmations, two manual traces; all 9 regenerated artifacts byte-identical.
```

手算例 diff 退出 0，4 请求、2 批、p99 为 210 µs，结束于 300 µs。另写整数逐时刻模拟器，每一微秒按到达追加 FIFO，设备可用且达到条件时发一批，以已完成批的服务时间区间和排队区间直接求交。针对 `random.Random(seed)` 的 120 个固定种子，随机产生 1–12 项、到达 0–13、记录数 1–3、容量 1–5、窗口 0–5、设定成本 0–3、逐记录成本 0–2 微秒，四种策略逐请求核对 ID、派发、确认、忙等与主动等待。

```text
480 replay cases matched independent integer-tick FIFO, including zero service and coincident arrivals
```

## 两个交付问题

1. **输入与结果同名会销毁复现输入。** 在临时位置运行以下命令。第一次退出 0，输入的四笔明细被输出批次表覆盖。第二次读取同一个文件退出 2。负责人 `/root/p03` 应在任何输出前检测输入与三个结果的路径或文件身份重合；复验原始文件哈希不变。

```sh
mkdir ../same
cp data/hand.csv ../same/batches.csv
python -B commit_window.py ../same/batches.csv --close-us 1000 --out ../same
head -2 ../same/batches.csv
python -B commit_window.py ../same/batches.csv --close-us 1000 --out ../same
```

```text
batch,first_request,last_request,size,records,trigger,eligible_us,start_us,ack_us,queued_before_dispatch
1,A,D,4,4,deadline,120,120,408,4
commit_window.py: trace needs columns request_id, arrival_us, records
retry_exit=2
```

2. **一次失败可能留下混批文件。** 在临时目录预置一个有效旧结果标记、一个与第二个输出同名的目录，运行重放。程序退出 2 时首个旧报告已经被覆盖，第三个结果没有产生。负责人 `/root/p03` 应在文件集写入前验证目标并采用一致的发布方式，保留已有完整结果，写失败后复验三件结果。

```sh
mkdir -p ../incomplete/requests.csv
echo OLD > ../incomplete/batches.csv
python -B commit_window.py data/hand.csv --close-us 1000 --out ../incomplete
head -1 ../incomplete/batches.csv
```

```text
commit_window.py: [Errno 21] Is a directory: '../incomplete/requests.csv'
dir_conflict_exit=2
batch,first_request,last_request,size,records,trigger,eligible_us,start_us,ack_us,queued_before_dispatch
```

研究的 17 个共同改善条件和 6 个反序在固定轨迹内获得支持。两个输出完整性问题均待修正与独立复验。
