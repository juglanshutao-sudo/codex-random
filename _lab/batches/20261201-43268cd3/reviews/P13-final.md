# P13 V2/V3 修复与稳定性最终复核

评审者 /root/p12。最终快照 8bec75ed9d544044e60ca5c4558371622f4916e5 的 topic-lantern--4326--p13 由 git archive 单独导出。V1 的科学基线、留出隔离与初次缺陷见 [P13-review](P13-review.md)。

**原缺陷已关闭。** 将 V1 评审用的同一份 byte[10] 异或 0x80 的损坏模型交给 predict，得到退出 1、空标准输出、`lantern: deflate-bad.gz: invalid or damaged compressed JSON model`。将同一份 [] 标签文件交给 render，得到退出 1、空标准输出、`lantern: labels file must contain a JSON object`。两者均无 traceback。改用正常文件后重开推理和命名索引渲染分别与发布的 JSONL、Markdown 逐字节相同。

**四次稳定性重训已复现。** 运行 `python3 -B -m unittest discover -s tests -v`，7 项通过。运行 `python3 -B stability.py fixtures/federalist.jsonl evidence/edition`，整份 JSON 输出与 evidence/stability.json 字节相同。

另以公开训练方法重拟各个备选模型，直接读取保存的词权重与段落 CSV。用词名匹配两个词表，缺词按零计算内积；遍历所有 6! = 720 个排列，选择六对余弦总和最大的排列。逐项与报告对照主题编号、余弦值、前十词 Jaccard、每个改变首选主题的留出段 ID 及总一致率。检验程序没有调用 stability.align、stability.compare 或其指派函数。暂移训练组按组名 SHA-256 顺序独立推导，13 个组均属于原训练集、与 17 个留出组无交集。四项结果均吻合。

|条件|首选主题一致的留出段|
|---|---:|
|种子 17|133 / 166|
|种子 59|108 / 166|
|种子 211|108 / 166|
|种子 1301，暂移 13 篇训练材料|99 / 166|

在声明范围内通过。这项检验支持编辑审读时关注可交换主题的重训波动，未检验其他时代语域的外推表现。
