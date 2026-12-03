# V3 方法与实现独立终审

评审人 /root/method。被审提交 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。核对工作树与提交的项目差异为空，并在临时目录按提交清单逐文件复算 Git blob SHA-1 后运行。首轮触发条件见同目录 method.md。命令均从项目根目录执行。

**通过。** 重做首轮种子 310 的 `python -B lab.py sample --servers 12 --batch 1 --horizon 100 --seed 310 --out q310.csv`、`python -B lab.py replay q310.csv --servers 12 --period 8 --out q310` 及 `python -B reviews/method_check.py q310/stale.csv`。输出 812 单、304 次选长队，其中 27 次反而等待较短；修订报告加入单号 190 的实数例证并准确解释此指标。复跑 reviews/reproduction_check.py，大时间点 100000000000.000001/000002 得到两条不同字符串，非整微刻输入返回 2 并指向第 2 行。

V3 新研究分别执行 `python -B lab.py study --out full`、`python -B compare.py full --out analysis`、`python -B lab.py study --batches 1 --periods 400 --out none`。对照 evidence/study、analysis、no-refresh 三套发布表，逐文件 diff 均为空。即时策略从批量 1 到 8 多等 0.789630，T=8 的交互为 0.006854 [−0.088522,0.092712]。T=400 的快照减随机差 0.144 [−0.157,0.445]。相同空公告下随机破平与均匀第一候选在分布上相同，单条路径可以不同。文章的反转结论适用于所测时间窗与刷新档位。

再把 sample、replay 改用默认种子 6300、horizon=400、T=8。在每台服务器记录先前分配工作的末次完工时刻，从逐单时间戳独立求候选的剩余工作量。只取 arrival≥100，按 (arrival mod 8) 分四段。四段的（请求数，较长队列次数，局部多等时间之和）分别为 (682,90,215.838618)、(673,233,611.408790)、(712,335,1086.397835)、(751,408,1618.566217)，与 phase.csv 一一相等。16 个种子的较长队列率末段减首段为 41.5525 个百分点 [40.5961,42.4362]。此处把早先分派固定，局部反事实不等于改变路由后的系统节省。13 项单测全部通过，无未闭方法问题。
