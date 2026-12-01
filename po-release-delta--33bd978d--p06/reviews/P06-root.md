# 模板格式回归的集成复验

主智能体未参与 PO 解析或格式签名实现。被测版本为 385b614。原独立评审 p05 的复现输入含同一个标记为 c-format 的 POT 条目，两个 PO 都缺少标记，新译文发生 %s 到 %d 的类型变更。使用原输入执行：

~~~sh
python -B po_delta.py fr-before.po fr-after.po --template pot --json
~~~

返回码为 1，计数为 introduced=1、fixed=0、inherited=1、blocking=1，修复了此例在 V1 的错误放行。该版本仍是受审过程节点，后续版本应再检查完整测试与真实样本。

最终版本 fd9b0ac 重跑 17 项测试全部通过。以同一组评审输入复测退出码仍为 1，新增 1、遗留 1、阻断 1。运行 evidence/real_catalog.py /usr/share/texlive/tlpkg/translations/fr.po 对实际发行目录重复变异验证，检测出 1 个新问题并退出 1。V1 误放行问题关闭。
