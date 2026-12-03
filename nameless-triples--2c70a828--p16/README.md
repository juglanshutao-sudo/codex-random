# 无名三元组

两次导出的 RDF 图分别把同一个匿名对象写成 `_:e0` 和 `_:c14n2`。数据维护者可以用本工具判断图是否等价，取出逐节点的对应关系，把规范结果的每一行追溯到两份输入。

Python 3.8+，只用标准库。从本目录运行：

```sh
python3 -B nameless.py compare examples/w3c-diamond.nt examples/w3c-diamond-relabeled.nt
python3 -B nameless.py canon examples/w3c-diamond.nt --format nt -o diamond.canonical.nt
python3 -B nameless.py compare examples/six-cycle.nt examples/two-triangles.nt
python3 -B nameless.py canon examples/two-triangles.nt --budget 24
```

第一条使用 W3C 已批准的 diamond 测试输入与其预期输出。四条关系在一个搜索分区内完成比较，报告 `equivalent`。其中原节点 `_:e0` 对应右图的 `_:c14n2`。右图规范文本第三行来自原文件第四行。第二条可直接生成 UTF-8、LF 结尾的规范三元组文件。第三条返回 `different`，尽管两个图中每个点的入度和出度都是一。第四条已经找到部分候选，但还差一个分区，返回 `undecided`。完整输出见 [W3C 比对记录](evidence/v2/w3c-comparison.json)。

| 返回码 | 含义 |
| --- | --- |
| 0 | 单图规范化完成，或两图等价 |
| 1 | 两图完成搜索且内容不同 |
| 2 | 输入、参数或读写错误，诊断输出到 stderr |
| 3 | 搜索预算用尽，可提高 `--budget` 重试 |

`canon` 默认输出 JSON。报告含规范文本、SHA-256、原标签到规范标签的映射、逐条规范三元组的输入行号、预算和实际访问数。重复语句归并到同一行，保留全部来源。`compare` 对两份输入分别使用预算，等价时再提供左图到右图的双射。具有对称性的图可以有多组合法见证，报告给出一组。`-o` 原子替换目标文件。未决时，JSON 可保存资源用量；`--format nt -o 文件` 保留既有输出。两图比较依据全文。

## 从原始文件重放证书

收到比较报告后，使用独立入口核验图等价结论。参数按报告、左输入、右输入的顺序给出。

```sh
python3 -B verify.py evidence/v2/w3c-comparison.json examples/w3c-diamond.nt examples/w3c-diamond-relabeled.nt --budget 0
python3 -B verify.py evidence/v3/prism-k33.json examples/prism.nt examples/k33.nt --budget 720
```

验证器只与搜索程序共用语法解析。它从源文件重新构造标签双射、排序三元组、摘要和来源行号，逐字段检查两侧报告。对等价结论，再将左图每一条关系按 `left_to_right` 改名，核查它是否出现在右图中。W3C 样本重放了 4 条关系、3 个空白标签，可用零次枚举完成。

对不等价结论，三元组数或空白节点数不同已足以区分两图。两种计数都相等时，验证器独立枚举所有候选双射。三棱柱与 K₃,₃ 试完 720 个双射，得出 `verified`；将预算改为 719 得到 `undecided`。若在过程中找出同构映射，会输出反例映射。等价见证若把某条关系映射到右图以外，会显示左图原始行号和缺失的映射后三元组。

验证器核验两图间的关系及每侧报告的来源，使用报告中的编号重建文本，不证明这些编号在规范搜索中取得极小值，也不复核搜索耗时或计数。它的预算单位是候选双射，区别于主程序的分区预算。退出码 0 表示结论已复核，1 表示证书有误，2 表示输入错误，3 表示未决。[等价证书重放](evidence/v3/w3c-verified.json) · [同度反例重放](evidence/v3/prism-k33-verified.json)

## 图与输入范围

`nameless-nt/1` 是本项目的规范文本格式。它作用于默认图，规范编号为 `_:c0`、`_:c1` 等，其字节格式独立于 RDFC-1.0。

* 输入为 UTF-8，可有空白行、行首或句点后的 `#` 注释。每行一个主语、谓词、宾语，以空格或制表符分隔，以句点收尾。主语为绝对 IRI 或空白节点，谓词为绝对 IRI，宾语另可为文字。
* 尖括号内采用带 scheme 的 ASCII URI 通用语法，支持路径、查询、片段、合法百分号编码、注册名主机和数字端口。IPv6 主机、用户信息、IRI 转义及非 ASCII IRI 在范围外。IRI 做逐字符比较。空白标签为 `_:` 后接字母、数字或下划线，后续还可以有短横线。
* 双引号文字支持 Unicode、N-Triples 的短转义以及 Unicode 标量转义；原始控制字符限用转义表示。支持 `^^<数据类型>` 以及二或三字母语言码加可选二字母地区码。语言标记统一小写，显式 xsd:string 与普通字符串合并。其他类型保留词法值（例如整数的两种拼写可为不同 RDF 文字）。无 Unicode 规范化、推理或图合并。
* 四元组、前缀、长字符串以及超出上述约定的语法会给出行号错误。图缺少节点即意味着该空白节点从未出现，单独的孤点没有 RDF 三元组表示。

## 搜索如何给出决定

记录每个空白节点的入边、出边、谓词，以及另一端的常量、颜色或自环身份；在各个有序颜色类里按这些完整签名继续拆分，直到分区稳定。选一个最小的未决颜色类，在其中逐个固定代表节点并继续细化。若两个候选节点的对换保持整张图，且其余节点固定，这两个分支能逐层对应，可跳过其中一个。检查仅需重放与这两点相接的全部三元组。在所有叶子的对应标号中取字典序最小的排序三元组文本。这里的最小范围是该搜索树产生的叶子。实现不依赖哈希无碰撞假设。

同构重命名保持初始分区、拆分顺序和每个候选分支的对应关系，所以完整搜索有相同的叶子文本集合。反过来，每个叶子只是原图的双射改名，两张图产生相同文本就有可重放的同构见证。预算以访问分区数为单位，根也计一个；它不代表秒数或内存。高度对称时搜索可达阶乘规模，未完成的树不能决定两份输入有差异。

同批或既有的语法树歧义与概念格工具处理不同对象。本项目的重点是保持有向、带谓词的三元组集合，并同时交付规范文本和标签对应证据。

## 复验

```sh
python3 -B -m unittest -v
python3 -B symmetry_probe.py | cmp - evidence/v2/symmetry.json
python3 -B probe.py
python3 -B probe.py | cmp - evidence/v0-probe.json
python3 -B nameless.py compare examples/w3c-diamond.nt examples/w3c-diamond-relabeled.nt | cmp - evidence/v2/w3c-comparison.json
```

[预登记实验与反驳条件](STUDY.md) · [实测记录](evidence/v0-probe.json) · [参照与数据许可](SOURCES.md) · [阶段记录](STAGES.md)

## 审查后的对称图复核

独立评审中的 K₃,₃ 与三棱柱各有 18 条有向关系，每个点的入度、出度均为三。运行以下命令比较两图，或用 `--exhaustive` 复核每个分支。

```sh
python3 -B nameless.py compare examples/prism.nt examples/k33.nt --budget 19
python3 -B nameless.py canon examples/k33.nt --exhaustive --budget 127
```

K₃,₃ 的访问分区由 127 降至 9，叶子由 72 降至 2。三棱柱依然访问 19 个分区、12 个叶子；旋转等对称性需要同时移动更多节点。报告的 `symmetry` 包含实际对换检查数、跳过的直接分支数及至多 16 组可重放的标签对。分区预算不包括对换检查，不保证运行时间缩短。

`python3 -B measure.py` 在三个完全二部图与一个有向八环上交替运行两种搜索，各执行五次并比较规范全文。在保存的 CPython 3.12.14 记录中，K₄,₄ 从 2001 个分区降到 13 个，中位时间从 34.72 ms 降到 0.45 ms。八环两种方法均访问 9 个分区，检查 28 个对换后中位时间从 0.26 ms 增至 0.37 ms。这些时间只代表本次机器和输入。[五轮配对原始测量](evidence/v3/timing.json)

[独立审查、修正与 V3 复验](reviews/README.md)
