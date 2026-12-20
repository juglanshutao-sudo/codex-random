# FDEEP-13021313-P02-R1 独立已有工作与来源评审

评审人 /root/p01，2026-12-04。原基线 `2cb25abb990d5c673b575d37a2c48078cc350a00`，签署的研究候选 **`c7d27f4faa46d4342570cb24846867172ab806f8`**。本人承担来源和结论边界审查，未参与本轮语料制作、实现或计时。以 Git 对象读取对应版本的协议、输入清单、查询、答案、测量实现、两次原始观测和研究报告。输入目录从冻结提交 `93ca2e0a42b61dfdcdd5a7408d689ea53d737f77` 到候选的差异为空。

**判定：通过。** 支持该 PR01 实现、该词典、这 16 条查询和该主机上的有限结论。相对原合成研究的新增贡献，是把有外部出处的符号检索、精确命中和逐查询验证的文件页状态结合起来，找到了两次同机执行均可见的反例。编码、布尔交集和页缓存管理机制已有公开实现或规范；这组数据不能为公开搜索服务选出通用最快的索引。

## 原始资料及与研究的对应

1. Apache Lucene 9.9.1 的 postings 规定固定 posting 数的 packed blocks、VInt 尾部和用于 advance 的跳表。其 ConjunctionDISI 按迭代器 cost 确定顺序，利用 advance 将迭代器推进到共同文档。与 R1 二词同时命中的集合语义一致。候选在计时段内解码两份完整 postings 再以双指针求交，并在计时前取得文件路径。在文档号域分页、每词单独建文件、是否跳过解码和词典查找这几项上均有实质差异。Lucene 源文件 blob 分别为 `877746641b46a7e307f4b4c8d23070d39655eba5` 与 `03091b748b1c5eb2bb90733e531854e9ec6fa862`。[Lucene99PostingsFormat](https://github.com/apache/lucene/blob/releases/lucene/9.9.1/lucene/core/src/java/org/apache/lucene/codecs/lucene99/Lucene99PostingsFormat.java) · [ConjunctionDISI](https://github.com/apache/lucene/blob/releases/lucene/9.9.1/lucene/core/src/java/org/apache/lucene/search/ConjunctionDISI.java)
2. 对照 CLDR 47 官方提交 `2ef784e3a4168bc2a43cd1b5b9839b6636f5899c`，其法语 XML 的 Git blob 为 `1c889bebc6955956db65c44de8ea07fc3d1a504f`，许可为 `861b74f3c812088755fd185d964e82a244503bbd`。两者与冻结输入的 Git 对象逐个一致。Unicode License v3 允许使用、修改和分发，要求随数据或相关文档保存版权和许可通知。快照包含原始 XML、完整许可和衍生数据来源说明，符合这里采用的分发方式。[法语源文件](https://github.com/unicode-org/cldr/blob/2ef784e3a4168bc2a43cd1b5b9839b6636f5899c/common/annotations/fr.xml) · [该提交许可](https://github.com/unicode-org/cldr/blob/2ef784e3a4168bc2a43cd1b5b9839b6636f5899c/LICENSE)
3. 同版本 Unicode LDML 第 2 部分 Annotations and Labels 明确区分可供朗读的短名（type=tts）和用于搜索的关键词，短名也可用于搜索。这为将二者合并建索引提供用途依据，但 CLDR 没有记录用户提交这些查询的次数或排列顺序。语料为法语编辑词典，包含标点、修饰符及符号组合，省略派生和回退注释。编辑顺序可能使相关符号文档号相邻。[LDML 注释规范](https://github.com/unicode-org/cldr/blob/2ef784e3a4168bc2a43cd1b5b9839b6636f5899c/docs/ldml/tr35-general.md#annotations-and-labels)
4. Linux man-pages 说明 `POSIX_FADV_DONTNEED` 尝试回收文件缓存页，脏页、部分页和实际回收结果均需谨慎解释。`mincore` 给出采样时的驻留状态。核对候选的 bench.py，写后 fsync，冷态对整文件给出建议，热态按页预读，然后在未预触的只读共享映射上逐文件核对驻留。两次原始文件各 1,440 条记录的驻留数均符合预设冷热条件。该证据支持目标操作数文件页的操作性定义，无法确定宿主、存储控制器或设备缓存的状态。独立进程仍在同一主机，尚缺跨设备复现。[Linux posix_fadvise](https://man7.org/linux/man-pages/man2/posix_fadvise.2.html) · [Linux mincore](https://man7.org/linux/man-pages/man2/mincore.2.html)

## 查询来源及代表性核验

直接从冻结 XML 解析关键字和短名，按符号首现顺序编号，再独立分词。得到 1,948 个符号、3,992 种词，其中 2,258 种仅见于一个文档。从查询计划逐条核对目标符号、官方短名、首词或首尾实词和冻结的 docID。16 条查询均能追溯到自己的源短名；独立扫描得到的完整有序 ID 列表与候选 answers.json 逐项一致。

|组别|检索词（冻结次序）|命中数|
|---|---|---|
|一元|visage；cœur；étoile；train；chat；violon；vélo；cactus|146，34，13，9，12，1，8，1|
|二元 AND|cœur/battant；pomme/verte；ours/polaire；chaussons/danse；brosse/dents；boîte/levé；camion/pompier；pleine/lune|2，1，1，1，1，2，4，2|

例如 boîte/levé 来自长短名 *boîte aux lettres ouverte drapeau levé*，按两词共现返回两个文档，并没有要求短语相邻或只有目标符号。作者手选目标和意图、按规则从已收录短名取词，使所有查询都至少命中原目标。此法能够检验真实词典内容的精确搜索，无法估计自然语言搜索的零结果率、热门查询分布、相关性或在线时延。提交顺序证明输入冻结早于公开测量，作者首次接触材料的时间无法由提交对象独立证明。

## 反向结果与可复现范围

我从两份原始 observations.csv 独立按同轮、同查询、同缓存配对，重算 15 对的中位比与同向票数。主测与重跑中，visage 的逻辑字节均为 gap 148、fill 53，热态 fill/gap 中位时延比为 1.251 和 1.248。cœur 的对应值是 39/32 字节与 1.227/1.215；cœur AND battant 是 42/37 字节与 1.147/1.153。三条查询均达到已登记的 gap 较快门槛。两次执行各有 15 和 10 个热态查询、1 和 2 个冷态查询判作 gap 较快；32 组中有 8 组在“有方向”和“未定”间变化。证据支持小负载读量及短时延可以排序相反，也说明多数冷态样本无法可靠地区分两种格式。以上复算使用既有原始记录；本人未另起一次主机计时。基线研究所报告的合成簇交叉区间仍仅属于其自身的集合密度、范围查询和逻辑字节指标。

签署 /root/p01 · 独立已有工作与来源评审 · 2026-12-04。
