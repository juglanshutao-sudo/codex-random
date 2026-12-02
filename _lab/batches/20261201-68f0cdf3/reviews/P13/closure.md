# P13 独立复验

复验人为 /root，未参与程序实现。终版提交 `c4610b0e09f1181a5713a59e75762b8e005ddc82`。在 Git 归档执行 `python3 -B -m unittest -q` 得 14 项通过。按原反例以 S→SS 或 a 加入 1,200 条 Ui→Ui Ui，输入 18 个 a，两种文法均得到 C(34,17)/18 = 129,644,790。对每种文法独立执行九次 parse，未加规则的中位数为 0.960 ms，加入后为 0.952 ms。V1 的同类测量曾升至 28.23 ms。本机实测仅用于检验此次性能回归。

执行 `python3 -B terrace.py examples/attachment.json '["I","saw","foxes","with","binoculars"]' --compare 1 2`，根计数为 2，共 11 个节点、12 个打包选择。检查可读语句，介词短语修饰 foxes 还是 saw，正对应 VP 的 [1,5) 区间。两树分别用规则 2、3，在 2、3 处切分。两侧独有的 [2,5) 和 [1,3) 与语法吻合。
