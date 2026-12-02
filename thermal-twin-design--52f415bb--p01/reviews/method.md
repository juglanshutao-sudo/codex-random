# 方法与实现独立评审

评审人 `/root/review_method`。V1 提交 `e10802071b46edf305e6ba07f8d30b49ad541c92`。对照研究登记、试验协议及提交差异，在干净导出目录内用 Linux x86-64 和 CPython 3.12.14，设置 OPENBLAS_NUM_THREADS=1。

实际运行 `python -B -m unittest -q`，4 项通过；`python -B study.py run --out /tmp/thermal-method-full` 完成全部七条件。逐字节比对 trials.csv、contrasts.csv、summary.csv、design.json、example.csv，五份均与冻结证据一致。读拟合器、设计器与传入参数，确认在生成同次序噪声后，三个日程使用同预算同估计程序。训练包络和生成真值分开，真实参数只用于合成观测与评分。等距和对数两种启动都用于交换优化，未将交换法记为全局最优。

运行自编 [方法核查](method_check.py)，命令为 `python -B reviews/method_check.py`。用数值中心差分和独立矩阵逆反算八个名义参数组合的最坏局部方差。等距 6017.7877、对数 1066.6496、Fisher 608.9453，与导出值相符。各有 12 个不同采样时刻，均满足窗口和最小间隔。以 differential_evolution 重新拟合例 CSV，最小 RSS 0.0010470327797596718，与程序 0.001047032779759663 相符，两个时间常数约 0.83879 和 3.89653 s。

从原始拟合参数另算 1,344 行损失与恢复率，21 组摘要一致。运行 `python -B study.py run --trials 8 --seed 68353 --out /tmp/thermal-method-extra` 更换噪声，主条件 Fisher 减等距平均损失 −0.07691，减对数 −0.07365。八次新样本只核查参数传播，正式联合判据仍依 64 次预定试验。正式结果相对对数采样的区间跨零，代码未把次要恢复率当作该联合判据的替代。

**V1 待修复，中等影响。** 对数值上难分辨但输入合法的两个相异模态，运行 `python -B study.py design --budget 12 --fast 1 --ratios 1.0001 --weights .5`。程序退出 2，显示 Out of range float values are not JSON compliant: inf。判据把病态 Fisher 矩阵映成无穷方差，序列化步骤丢失科学原因。已请作者给近奇异包络显式结果或可操作诊断，并复验 design/run。上述固定七条件结论不受此边界影响。

## V3 独立复验

从 `604f1e01eac246bd6d2a7416fcac983125da1e08` 单独导出，完整 4 项单测通过。重新运行原失败 design 命令；程序返回 2 并明确指出 Fisher 信息数值奇异、相对特征值阈值为 1e−12。对同一近合并包络运行 `python -B study.py run --trials 2 --fast 1 --ratios 1.0001 --weights .5 --out /tmp/thermal-close`，在建输出目录前给出同一科学原因。再次执行独立差分、连续优化和全部原始损失检查均通过。V1 的报告序列化问题已修复。

运行 `python -B budget_sweep.py /tmp/thermal-budget-final`。6、12、24 次采样，每种 32 对，三方法共 288 次拟合。trials.csv、summary.csv、protocol.json 三份与冻结 evidence/v3 逐字节相同。以逐行快慢时间常数重新计算损失，再用同试验号与 Fisher 作差复算配对标准误，9 个摘要吻合。Fisher 的三种预算平均损失依次 0.1609002、0.1024404、0.0723049。每种预算使用各自独立噪声流，属于补充敏感性结果，未当作同一轨迹逐级加样的因果估计。V3 在所述方法和实现范围内通过。
