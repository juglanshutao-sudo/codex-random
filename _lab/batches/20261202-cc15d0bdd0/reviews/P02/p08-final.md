# P02 独立终审 · 问题、原作与假设

结论为通过。/root/p08，2026-12-03，冻结 65143f9807ede9dff2e5750a1cbeb667a192b7dc。Linux、Python 3.12.14。复核 README 修订、alignment.py 的条件计数与重加权、report.py 的分母和归档接口。新数据置于 /tmp/cc15-p08-review/p02，项目源码未修改。

```sh
python -B -m unittest -q
python -B burst.py scan --out /tmp/cc15-p08-review/p02/final
diff -qr evidence/run /tmp/cc15-p08-review/p02/final
python -B report.py /tmp/cc15-p08-review/p02/final --width 6
python -B alignment.py evidence/run --depths 1 2 --width 6 --period 8 --mass 15 0 0 31 0 0 0 0
python -B burst.py scan --payload 0 --depths 1 --out /tmp/cc15-p08-review/p02/one
python -B report.py /tmp/cc15-p08-review/p02/one --width 2
```

六项测试通过，164480 条默认试验重建，原始档案逐文件一致。V1 意见的来源归属已明确，H2 为教学强化命题，六位第一例来自 V0，另三次反转来自 V1。恢复、拒收、错交、给定交付的错误率全部直接呈现。宽 6，深度 1 为 0/158/93，深度 2 为 0/75/176；条件分母分别 93、176，两者皆为 100%。一字帧宽 2 全部 7 个起点被拒，报告 n/a。

独立用 csv.DictReader 解开 starts.csv 的两个逐起点字符串，逐项将 M/S/X 归为错交。V1 反例的净差 83 包括 128 个新增与 45 个避免的错交。起点 mod 8=0 时，32 个机会从 0 增到 32 个错交；余 3 时，31 个机会从 31 降到 16。按两类质量 15:31 得精确风险 31/46 对 31/46。将首权重改为 14、16 的实际命令分别得到 −1/45、+1/47。故新机制能在同一宽度展示正负两个方向与交界点。此结论取决于类内均匀、设定的通道与接收器动作。尚无观测通道的起点分布，作者已合适地限制其外推。无需再复验。
