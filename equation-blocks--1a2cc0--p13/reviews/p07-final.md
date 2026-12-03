# P13 V3 独立终验

最终复验提交为 6d09ac89，结论通过；原反例已关闭。负责评审的任务为 /root/p07。以下记录先列 1cfa0d39 的首次终验，再列修订复验。按项目归档的六项源码 SHA-256 检查均通过。其中 blocks.py 为 f3be5e12b3939e58063a99854e60d00598e0a9e79da6baf6103d0b34c8bb05fd、market.py 为 5c4637e7ee0899813e6a669e8b2afe2833672748bb857a4b630afbfdeaf1bdf0、run.py 为 50456d0506b2771dcecea57ae3be87939062bae0f311e03325b53d75462aabc3。

## 在项目目录复验

```sh
sha256sum -c evidence/v3-source.sha256
python -B verify.py
python -B check_regions.py
python -B check_market.py /tmp/1a2-bcsstk01.mtx.gz
python -B reviews/p07-final-check.py /tmp/1a2-bcsstk01.mtx.gz
```

真实文件取自 [NIST BCSSTK01](https://math.nist.gov/pub/MatrixMarket2/Harwell-Boeing/bcsstruc1/bcsstk01.mtx.gz)。本地归档的压缩 SHA-256 为 567560f75b952d9c14c0d193ded5d80370d7ca26fe49f9e67deee55f22e55699；解压后为 90681443b885c9b8781354fa6bfeab8ecb8c53f0f7a4a8961cc4469eb6e2a187。

## 从正常 CLI 得到的证据

- V1 提交过的冷/热两组争用和特殊字符名合入一份新自造输入。V3 返回两个独立的 2 方程/1 变量 Hall 缺陷，以及两个孤立方程和一个孤立变量各自的差额 1。把方程、变量、关联三列分别倒序，完整 JSON 一致。文本明确显示 `["∅"]`、`["x, y"]` 和 `[]`。README 已纠正最小顶点覆盖上界的推理方向。三个原始问题均已解决。
- 正常读取真实 .mtx.gz 后，同 SciPy 1.17.0 的 sparse matching 独立比较，48×48、400 个有效位置、秩 48、一个 48×48 方块。逐一查阅返回匹配的 48 对原始稀疏位置，均非零且没有重复使用行或列。另跑作者的 689 种小图、1,344 个最大匹配与 13 项非法 Matrix Market 检查通过。
- 独立从真实入口输入越界坐标、虚部非零的 Hermitian 对角、无效 JSON、截断 gzip 及压缩校验不符样本。五项均无报告、退出码 2，带简短诊断。

## 1cfa0d39 发现的未通过项

将独立脚本内的合法压缩矩阵的 deflate 起始字节翻坏后，以 `run.py bad.mtx.gz --json` 读取，标准输出为空，但程序退出 1 并打印 zlib.error 堆栈。文档对畸形输入承诺退出 2。独立脚本最后一个断言复现该差异。损坏文件没有被当成成功分析，其失败反馈不符合约定。在下一次冻结后重跑相同用例，应退出 2、无标准输出、无堆栈。当前结构计算与 V2 缺陷定位通过，V3 错误处理尚待修正。


## 6d09ac89 修订复验

六个源码指纹与修订清单逐项相符，market.py 的 SHA-256 为 d8adb72cb4321017d08695191c0d6dfc3c1c108de4732e9aaafcf73b759d9127。使用完全相同的 reviews/p07-final-check.py 和原先的 BCSSTK01 压缩档重跑，原破损 deflate 流此次退出 2、标准输出 0 字节、无堆栈，另外五个错误样本也满足同一约定。脚本全部断言通过，程序返回 0。

再执行 verify.py 与 check_market.py 的真实基准流程，全部通过。独立复验确认冷/热两处缺额与三个孤立点的归属、输入顺序不变性、人读名称边界、真实 400 个矩阵位置和 48 条合法配对。6d09ac89 在上述使用流程及出错路径通过终验。
