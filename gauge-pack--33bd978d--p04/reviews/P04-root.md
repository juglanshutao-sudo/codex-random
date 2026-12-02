# 批次集成复验

主智能体未参与编码器或时间戳校验的实现。评审 p01 在 75d79d6 提交上以时间戳 20、10、10 重现了自定义采样导入的错误。用 git archive 从 d07e750 提取项目，重新使用同一份输入运行：

~~~text
python -B experiment.py --observed badclock.csv --out reversed
experiment: observed CSV line 3: elapsed_us must be nonnegative and strictly increasing
~~~

命令返回非零，未创建输出路径。实测样本重跑 9 组单测均通过，重新生成 results 全树后，逐文件比较没有差异。命令为 python -B -m unittest -q、python -B experiment.py --out replay、diff -qr evidence/results replay。此项独立复验关闭 p01 所报告的导入问题。

试验报告的范围仍是所述混合轨迹与两条实际表计。16 条主要轨迹共节省 11,718 字节。压紧选择符是单独的扩展对照。
