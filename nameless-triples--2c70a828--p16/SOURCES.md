# 参照与数据

2026-12-02 读取下列资料，比较范围如下。

| 读取对象与定位 | 做到了什么 | 本项目的取舍与差距 |
| --- | --- | --- |
| W3C，RDF Dataset Canonicalization，Recommendation 的 Introduction、§3.1 和 §7.1，从仓库固定版本取出 publication-snapshots/REC/Overview.html 阅读。[规范](https://www.w3.org/TR/rdf-canon/) | 将空白标号的可重复比对列为使用场景，规范化定义含输入标签映射，讨论在高度对称输入下终止。 | 覆盖单个默认图。明示分区访问预算，生成本地规范文本；不生成标准 RDFC 字节或签名。 |
| W3C，RDF 1.1 N-Triples，直接读取 Recommendation 的 RDF Terms、Grammar、Escape Sequences。[语法](https://www.w3.org/TR/n-triples/) | 定义 subject/predicate/object 角色、引号内外的语法、blank node label 与语言和类型文字。 | 扫描完整行，只接受 README 所列子集。引号内的 `#` 与 `_:` 保持文字意义，超出子集的行带行号拒绝。 |
| RDFLib 7.1.4，直接读取 compare.py 的 _individuate、_refine、_traces 和 isomorphic。[源文件](https://github.com/RDFLib/rdflib/blob/7.1.4/rdflib/compare.py) | 在未分开的颜色类中选择节点，比较实验路径并利用对称生成元剪枝，提供图同构 API。 | 本项目不依赖 RDFLib，V2 检查候选两两对换是否为真自同构，保留全枚举模式用于对照。尚未覆盖需同时移动多个节点的生成元。 |

数据来自 W3C rdf-canon 仓库提交 `5ffaaa13c0e19a2a2f9e60d0ecd9efaf3edab633`。通过 git show 读取 tests/manifest.csv 中的 test020 “blank node - diamond” 和两个原始字节文件。二者均只含三元组，换成 .nt 文件名，内容原样保存。右侧是 W3C 的 RDFC 输出，在此作为独立标注的等价图输入。[W3C 测试目录](https://github.com/w3c/rdf-canon/tree/5ffaaa13c0e19a2a2f9e60d0ecd9efaf3edab633/tests/rdfc10)

| 本地文件 | 上游文件 | SHA-256 |
| --- | --- | --- |
| examples/w3c-diamond.nt | test020-in.nq | fdc56ad22cbe5f590da7b7bd537d57b3bbc072f0aebb35c04a9d620344062cfb |
| examples/w3c-diamond-relabeled.nt | test020-rdfc10.nq | c8136cd87e6ef2a278f2f3e017f5aabff154ab5d6a4793b4564bafb1728e71fb |

仓库的文档使用 W3C Software and Document License。测试目录有单独的许可声明，这两个文件采用其提供的 W3C 3-clause BSD 选项。环样本由本项目生成。三棱柱和 K₃,₃ 样本根据仓内独立评审的图定义重建。运行环境为 Python 标准库，无新增第三方运行依赖。RDFLib 仅作方法参照，无源码复制。[上游测试许可](examples/W3C-TEST-LICENCE.md) · [BSD 许可全文](examples/W3C-BSD.txt)
