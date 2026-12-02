# P11 最终独立复验

评审 /root/close_system，未参与本作开发。在 Linux 与 Python 3 上检验提交 0fee5772764a9f393dc73d7c8b183164b1c349b2 的独立快照。运行 python -B -m unittest -v，全部 7 项通过，包括非法接线不会推进时钟、存档恢复、同刻消息释放以及可接列表与逐线原因一致。

P11-1 已关闭。实际开局及后续线路显示占线分钟与送达得分。在用、检修及超时由独立的可接动作集交叉校验。

P11-2 已关闭。在原验收案例之外运行 python -B exchange.py --story ferry --seed 4 --demo deadline --compare 0 wait，首分钟改为等待后，交班积分由 20 降至 18，少送达船员晚信。另起交互进程逐步输入 wait、3/B、1/A、4/C、wait、wait、6/C、7/B、8/A、9/B、wait、wait，实玩产生的交班簿与反事实输出的 21 条记录完全相同。没有剩余阻塞。
