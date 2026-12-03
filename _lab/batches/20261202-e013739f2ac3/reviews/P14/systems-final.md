# P14 逆邮时钟 · 独立系统终审

评审人 `/root/review_systems`，批次 `20261202-e013739f2ac3`。本次只运行冻结的 V3 `c2e635808e7428897bf20c251a6d410488b40de7`。以下命令使用同一目录与环境变量。

```sh
cd /workspace/e013-control/frozen/c2e635808e7428897bf20c251a6d410488b40de7/straggler-post--e013--p14
review=/workspace/lab-dec02/_lab/batches/20261202-e013739f2ac3/reviews/P14
```

## 原初审问题

全部 10 项测试通过。原独立 31 种调度产生 22 次回滚，四条预期提交与两处终值逐字段均相同。嵌套 `op`、规则名 `r`、初值名 `p` 的重复键均返回 2 并指明字段；合法 set 对照提交 9。失败的第三次命令报告 `脚本第 3 项 ["deliver", "+x"]`，在途还列出 +z#1、+y#3。首项错误、脚本预算、自动排空预算与反信先达按预期有别。两个项目原始比较文件在本次重跑均无 diff。

## 新能力的独立使用

另造两进程模型，p 初值 3，先执行晚时刻 +1 并发送暂态 4，再补入早时刻 set 10。手算稳定日志为 a 输入 10、3→10；z 输入 1、10→11；z/0 输入 11、7→11。把更正时的旧子信分别停在网络、接收队列或已执行历史。两种取消模式共六次 CLI 运行，全部三行和终值 p=q=11 相符。网络阶段，显式/直接模式投递 5/3 次；接收队列阶段 5/4；已执行阶段 5/5。前两种直接模式各移除 1 个物理实例，已执行阶段需要 1 封反信，与手算一致。

```sh
python3 -B -m unittest -q
python3 -B evidence/check_inputs.py | diff -u evidence/v2-after.txt -
python3 -B evidence/compare_cancel.py | diff -u evidence/v3-comparison.json -
python3 -B "$review/probe.py"
python3 -B "$review/final_probe.py"
```

**通过。** 原有编辑和调度错误均可定位，两种模式的消息计数有实测区别且所有已提交内容一致。结论限于有界模型和共享地址空间，不能据投递次数推断跨机耗时。
