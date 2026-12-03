# 独立评审与复验

原始系统评审来自批次评审者 `/root/systems_review`，评审基线为 `454516ca76a589479fcb66bf260dd9b7f840d104`。评审者独立生成 190 对三状态自动机，以同步代价松弛核验：104 对不等价、86 对等价，与 V1 相符。另手查大小和高度冲突、共享二叉树、空基树域和输入错误。下列 V2/V3 的重跑由本项目实现者执行。[独立原文](../_lab/batches/20261202-3a62e0c216f4/reviews/systems/P14.md)

|独立评审发现|实现与复验|
|---|---|
|V1 会把合法但未完全共享的 DAG 行数认证为不同子树数。|在 V1 重现 f(a,a) 的三行编码报 3 种子树。V2 用符号及有序子结构 ID 归并；共享、拆分两份报告都验证为 3 个展开节点、2 种子树。篡改行出现次数仍退出 2。 [V1 输出](evidence/v1-split-reproduction.json) · [V2 输出](evidence/v2-split.json)|
|两个常量加无规则的 18 阶符号会耗尽默认预算；等价结果缺少重放入口。|V1 同一输入实测退出 3、stdout 为 0 字节。V3 将搜索改为按显式规则选择孩子，计数推导双陷阱可达性；`compare` 返回等价并附可构造状态对闭包。独立于搜索顺序的 `replay` 验证闭包、终态性和不可达报告。 [样例](examples/sparse-rank18.json) · [V3 原始输出](evidence/review-cases-v3.json)|
|需要区别真实分歧与资源不足。|一侧新增 b 终态时，实际 CLI 找到 1 节点右侧见证；只在左侧添加 wide(A,B,…,A,B)→A，得 19 节点左侧见证，由 3 行表示，叶子各出现 9 次。设置预算 1 后自动化确认比较与等价重放均退出 3，无 stdout。|

复现命令：

```sh
python3 -B review_cases.py > /tmp/grove-reviewed.json
diff -u evidence/review-cases-v3.json /tmp/grove-reviewed.json
python3 -B -m unittest -v
python3 -B validate.py > /tmp/grove-matched.csv
diff -u evidence/matched.csv /tmp/grove-matched.csv
```

评审后本地运行 13 项单元测试，并对原先 224 对输入复验两种报告。实测比较只涉及本项目的两个版本；文献中的优化库没有在本机执行。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
