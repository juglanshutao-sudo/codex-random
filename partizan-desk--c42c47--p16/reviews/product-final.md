# P16 左右棋值册 · 产品终验

独立评审 /root/systems_review。冻结提交 `1faa0bdfa05c0ae3716a6c4d58d0a1feda1686da`，Linux x86_64、CPython 3.12.14。按照该提交的路径、树与 blob 哈希复制到全新临时目录，所有复现均在该副本的项目目录执行。评审未修改实现、演示和测试。

## 长规范形复开

另外新写普通 Nim 堆命名册 own1…own9，每侧可移向零或任一较小堆，随后附加无关定义 `irrelevant = 128 + (-128)`。分别运行：

```sh
python -B desk.py --book review.pzn --json --export-book h5.pzn inspect own5
python -B desk.py --book h5.pzn --json compare result_G original_G
```

另用导出的完整 pd_ 别名替换 result_G，换 own9 和新输出路径再做一遍。两次重开均返回“=”，两个偏序均为 true。own5 的别名为 `pd_834b61fb26190d30f61da82c5f94ab9c87b9982307582600a826109ecd0bf073`，闭包 1 个别名；own9 闭包 5 个。之前带 @ 且以数字开头的别名故障已关闭。

## 代数、见证与边界

- `python -B verify.py --raw pairs.csv.gz`、`python -B verify_v2.py`、`python -B verify_v3.py` 均返回 0。逐对压缩 CSV 与 evidence/day2.csv.gz 字节相同，后两项 JSON 与归档字节相同。256 个生日至多 2 的形状、65,536 个有序对中，59,136 个不等价对都给出区分上下文，6,400 个等价对的两个差和均为 0。显式树走访 4,345,344 次，差异 0。确认资源不足退出 3、语法错误退出 2、同名导出不覆盖和 3,000 项别名链。
- 另经公开 `desk.py --json compare G H` 检查：1 和 3 独立都是 L，加入自动上下文后 P/L；−1 和 −2 独立都是 R，加后 P/R；* 与 {1|0} 独立都是 N，加后 P/L。1+(-1) 对零则给 equivalent。手动选择不能区分的上下文保留 inconclusive；严格需要代数关系时可用 --relation-only。
- Conway 与 Siegel 的有限常规制等价关系在这里有可重新导入的见证，并通过内置显式树交叉核对；没有声称与一个实跑的 CGSuite 安装一致。全范围枚举限生日 2，输入还有状态、大小和递归上限，有环和反常规制不在适用范围。

本次产品终验通过。初审的别名语法、独立重用与多余子局问题均已复验。
