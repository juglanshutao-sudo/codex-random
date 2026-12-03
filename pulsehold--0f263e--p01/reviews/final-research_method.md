# P01 方法终验

审核人 `/root/research_method`。被审提交 `4c0c6467b4ec9f224993cef62df28582e9a6044a`，2026-12-03。取该提交的 47 份项目文件，在独立目录复测。**通过，关闭 V1 关于信号质量和对照公平性的意见。**

V2 的分组点 ETA 仅从各质量组的调参日选择偏移，steady 为 +15 秒，variable 为 +45 秒。原始整数账本复算得到分组分布减分组点估计 −5.11287 [−7.31702, −2.90873] 人分钟/接驳，分组分布减合并分布为 −0.01554 [−0.50766, +0.47658]。原本主对照的 −3.78035 人分钟得以保留。四法获得同一实际到站状态与客流，两项事后消融清楚标示，质量分层的增益仍未确定。[V2 逐日对照](../evidence/v2/ablation-contrasts.csv)

另从 inputs.csv 的 768 条测试接驳逐条计算整数成本，按同一天配对。分别用零扰动与由 seed/day/index 确定的 −7 至 +7 秒扰动，扫描 0 至 60 秒。独立计算与 122 行 drift.csv 的均值和两个区间端点最大绝对差为 5.33×10⁻¹⁵。两个面板首次出现正均值分别在 16 秒和 19 秒。无扰动的 +15 到 +16 秒间分布模型新增错乘 694 人次，对照为 462。网格离散性、同一批天重复使用和单点区间均有说明，真实运营阈值需另取独立线路资料。[漂移数据](../evidence/v3/drift.csv)

复跑命令在项目目录执行。`python -B reviews/method/check.py`、`python -B -m unittest -q`（12 项通过）。独立漂移复算按上述三列各取日均、再用 31 自由度的 t 界；`python -B plot_frontier.py evidence/v3 /tmp/drift-final.png` 从结果表重绘的图与保存的 drift-frontier.png 逐字节相同。`python -B frontier.py --start 16 --stop 15 --out /tmp/pulsehold-invalid` 返回 2 并报告扫描端点次序错误。
