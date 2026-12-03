# 阶段与执行记录

## V0 · 验收分母

目标为区分未读档与读龄比例为零，并检查读龄鱼没有重复计入总体。Python 3.12.14，输入为工单规定的手工频数。独立探针只计算单个调查层。执行命令及原始输出如下。

```bash
python3 v0_probe.py > evidence/v0/spec.csv
```

观测到年龄 1/2 期望 35/75，已分配 110、未分配 7、总计 117。[原始结果](evidence/v0/spec.csv)。此阶段尚无分层 CSV 工作流。

## V1 · 调查员端到端导出

增加 CSV 入口、严格计数校验、分层精确抬升、四表输出和真实案例聚合。先完成全量输入校验和结果计算，随后通过临时目录发布完整结果。下列命令在空的目标目录名下实际执行，已生成的结果与测试日志随目录保存。

```bash
python3 prepare_spot.py examples/spot > evidence/v1/prepare.txt
python3 catch_age.py examples/spot/lengths.csv examples/spot/ages.csv evidence/v1/spot > evidence/v1/spot.txt
python3 catch_age.py examples/spec/lengths.csv examples/spec/ages.csv evidence/v1/spec > evidence/v1/spec.txt
python3 -B -m unittest -v test_catch_age > evidence/v1/tests.txt 2>&1
```

6 个测试通过。SQL 从逐尾数据独立按长度和年龄分组，核对 5 个年龄类别；读龄合计 72 尾，估计 403 尾，未知 0 尾。对两层的同名体长档交换输入行次序后，四张表逐字节一致；一层保留 7/3 和 14/3 的期望，另一层 10 尾全分给 2 龄。测试也覆盖无读龄、空总体、孤立读龄键、重复、无效数字和已有输出。[测试原文](evidence/v1/tests.txt)

未闭项为独立评审与后续实改、对照复验。统计量仅限当期同层点估计。用户可按 README 的临时目录命令重新跑整条链。
