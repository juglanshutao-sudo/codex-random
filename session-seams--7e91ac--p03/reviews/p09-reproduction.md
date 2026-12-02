# P09 独立复现 / V1

冻结提交 bda85af380ef2cdb8fc21781c84e9264a04cca12。本人未参与实现，复制快照至 /tmp/p09-reviews 后运行。2026-12-01。

- 在副本运行 `python -B -m unittest -v`，6 项通过。`python -B seams.py verify evidence` 返回 “Verified all four experiment CSVs.”。样例 `python -B seams.py infer evidence/example.csv --method gap` 返回 0,0,1,1，与说明一致。
- 独立反例用同一用户、同一意图的四次阅读，时刻 [0,1,2,3]，再整体平移 1799 秒。先后调用 `partition(stream,method,1800)`、`score([0,0,0,0],pred)`：平移前两法均有 6 个 TP；平移后 gap 仍为 6，clock 的分组为 [0,1,1,1]，TP=3，误拆=3。时差和真值均未改变。建议 P1 以同一流在多种钟表相位上配对，报告结果范围，目前一组用户固定起点不能独立隔离相位影响。
- 调用 `metrics(score([0,0,0,0],[0,0,0,0]))` 可复现 ZeroDivisionError，真实边界数为零。现有固定实验每个用户都有多种意图，因此四表未受影响。建议 P2 为零分母输出未定义并保留原计数，同时测试单任务与全单事件任务。
