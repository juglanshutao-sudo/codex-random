# 独立产品审查

## 第一轮实操 · 4d4f2eca

本目录与基线的 git diff 为空。查阅 counter.py 的分支优先与两微步跳转、machine.py 的分数约分和首条命中、courier.py 的边界与预算。Wolfram 函数页对 FRACTRAN-1 的执行规则与单分数转移算例可直接和 raw 对读，实际执行使用本项目的 Python 解释器。[Wolfram Fractran](https://resources.wolframcloud.com/FunctionRepository/resources/Fractran/)

- 在独立副本执行 python -B -m unittest -v 与 python -B evidence/grid.py。8 项测试通过，0–4 双计数器网格 25 组的原始分数机末值与解释器对齐。独立用 compile 另写分数表及符号表，再从文件调用 compare，(3,1) 恰好 7 条源指令、14 个微步、末值 891；(0,1) 两微步停在 33。raw 单步从 120 到 156、再从 156 到 84。使用换序表的分歧在第 2 微步，实际 done,3,1，期望 give,2,1。证据覆盖有限执行前缀。
- 负例：新建仅含“h: HALT”的源码。分数表三行依次为 7/11、7/13、1/5。用 compare 加 --a 0 --b 0，结果退出 1，正确报告源停机而目标仍可运行，但没有给出哪一条目标分数或它将前往的整数。另行 raw 从 5 执行确认规则 3 将它送到 1。对正在查错的读者，停机侧的报告比普通错跳少了定位信息。建议 mismatch 给出实际首个可运行规则及乘前/预期乘后整数，区分未执行的诊断和已执行的事件。复验以此反例查到 3、5、1，且空表配 HALT 依然退出 0。核心编码与预算通过，分歧定位待补。
