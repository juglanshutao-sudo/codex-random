# 资料核对

查阅日期为 2026-12-01。预案保留当时的链接。独立评审随后核对以下版本，用于追溯。项目只引用格式和研究思路，全部代码、示例、图和输入序列自行生成，无第三方源码复用。

|资料|核对的差异|复查入口|
|---|---|---|
|Apache Lucene 9.9.1（Apache-2.0）|Lucene 以 posting 数组织块，VInt 用于尾部，跳表存索引。实验改为文档号页并在页首重启。|[9.9.1 源码](https://github.com/apache/lucene/blob/releases/lucene/9.9.1/lucene/core/src/java/org/apache/lucene/codecs/lucene99/Lucene99PostingsFormat.java)|
|Apache Parquet 编码规格（Apache-2.0）|通用混合格式区分重复值和打包段。实验包只表示零字节、全一字节与字面串。|[核对的 Encodings.md Git blob](https://api.github.com/repos/apache/parquet-format/git/blobs/0a07100af489272f1c7352e320ad8b8caa47d020)|
|RoaringBitmap 可移植格式|Roaring 的偏移表按 cookie 与容器数有条件写入；实验对所有可能页统一计费。|[核对的格式说明 Git blob](https://api.github.com/repos/RoaringBitmap/RoaringFormatSpec/git/blobs/8a54277708fb477a5e18c10caf5a3102559161f8)|
|Lemire、Ssi-Yan-Kai、Kaser，2016 年期刊文章，arXiv 修订版 v4|已知长连续段有利于压缩；本文对自定义受控格式运行实验，报告有条件的数值边界。|[论文 v4](https://arxiv.org/abs/1603.06549v4)|
