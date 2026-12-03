# 独立工作流评审 · 线盘余量簿

首轮基线 `343b7daa`，Python 3.12.14。项目范围的 `git diff 343b7daa` 为空。在独立临时副本读取 README、DESIGN、SOURCES、`spool.py`、`test_spool.py`，对照 Marlin 的 M204、M205 参数手册。

`python -B -m unittest -q` 通过 8 项。`python -B spool.py examples/bp_case.gcode.gz --diameter 2.85 --density 1.24 --available 10` 返回 1，报告 1407.43451 mm、11.133443 g；首次超额第 43253 行、第 49 层，9.999790 → 10.002441 g。CSV 的部分失败保护和两种挤出模式均由本次执行的测试覆盖。此结果是指令模型，未试打。

## 单头文件中 T 参数的解释

```sh
printf '%s\n' 'M204 P500 T1000' 'G1 E2' > /tmp/p05-workflow-travel.gcode
python -B spool.py /tmp/p05-workflow-travel.gcode --diameter 1.75 --density 1.24 --available 1
```

实际返回 2，诊断为 `line 1: multiple tools are outside the single-spool model`。代码在分派指令前检查所有非零 T。M204 T 是空驶加速度，M205 T 是最小空驶进给速度；两者均不改变线盘。这也出现在另一个实际切片样本中，`M204 S1250 T1250` 容易触发相同问题。预期 2 mm 新料且返回 0，带多个工具的 `M104 T1 S170` 应继续报行号。应分别测试 M204 T1000、M205 T1 及真实工具选择。[Marlin M204](https://marlinfw.org/docs/gcode/M204.html) · [Marlin M205](https://marlinfw.org/docs/gcode/M205.html)

首轮结论：公开夹具和短轨迹通过，已声明可接受的加速度指令存在误拒，待复验。
