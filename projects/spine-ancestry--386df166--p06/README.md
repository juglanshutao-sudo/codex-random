# Spine Ancestry · 声部行迹

计算音乐学者可以从一个初始声部追到乐谱中的物理行、列和原始令牌。交换改变列号，拆分可让同一声部在一行占两列，合并可使一个音同时拥有多个来源。工具接受 UTF-8、制表符分列的 Humdrum 文件，输出可在分析脚本中继续使用的 TSV 或 JSON。

## 试读一段乐谱

在本目录使用 Python 3.8 或更新版本，只需标准库。

```sh
python3 spine.py extract examples/concurrent.krn --root 2
python3 spine.py trace examples/concurrent.krn > ancestry.json
python3 spine.py why examples/concurrent.krn 8 2
python3 spine.py extract examples/mozart.krn --root 2
python3 spine.py trace - < examples/guide.hum
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

在 [交错练习谱](examples/concurrent.krn) 中，第二个起始声部在第 3 行唱 4E，在第 6 行拆成第 2 列的 4d 和第 3 列的 4a。第 7 行与来源 3 汇合，第 8 行第 2 列的 4c 同时归属来源 2、3。[可直接查看的提取结果](evidence/v1-extract.tsv)

| 变换发生行 | 下一条记录从左到右的来源集合 |
|---|---|
| 2，声明 | 1 · 2 · 3 · 4 · 5 |
| 4，交换两端，同时拆分、新增、终止 | 5 · 2 · 2 · 3 · 6 · 1 |
| 7，三个相邻列合并 | 5 · {2,3} · 6 · 1 |
| 9，再次交换两端 | 1 · {2,3} · 6 · 5 |
| 11，全部终止 | 空 |

## 输出与机制

来源 root 从 1 起按文件中出生顺序编号。初始声明和新增声部各自获得新来源。拆分子节点继承父节点的根集合，合并节点取所有父节点的并集。每次路径变换都先读取同一份行前列序，再生成行后列序。交换保留节点身份。一次全部终止后可开启新段，后续编号保持唯一。

`trace` 的 `nodes` 按编号列出来源、父节点、产生事件和 1 起算的行列坐标。对于新增，出生坐标指向触发新增的 *+ 字段。行内 `tokens[i]` 对应 `nodes[i]`，`after` 是变换后的列序。全局记录单独保留原文。`extract` 逐行输出所选来源的每个数据字段，包含小节线、休止符、空令牌和完整和弦文本。它保留原谱物理坐标，供人工回查或联接其他数据。

拒绝错误行宽、空字段、悬空或过多交换、孤立合并、合并不同专属解释、路径与普通解释混排、新增后缺声明，以及文件末尾仍有活动声部。语法错误写入 stderr、返回码 2。音高、节奏和持续音语义属于后续使用提取结果的分析步骤。

## 从音符反查

`python3 spine.py why examples/concurrent.krn 8 2` 取原表第 8 行第 2 列的 `4c`。输出 `field` 给出原令牌、节点 9 和来源 2、3。`events` 只含形成它的 5 个节点。第 7 行的三个 `*v` 合并了节点 6、7、3，前两个追回第 4 行对节点 2 的拆分，最后一个追回第 2 行第 3 列的初始声明。公共先祖只列一次，每一条父边都保留。追查新增声部会止于触发它的 `*+`。

`moves` 列出这些先祖因交换或其他列伸缩而改变物理位置的记录，`from` 和 `to` 分别取行前和行后坐标。查询路径行自身时按行前的身份解释。全局注释没有声部坐标。完整计算过程可查看[反查 JSON](evidence/v3-reverse.json)。

## 参照与验收

- Humdrum Toolkit 用户手册第 5 章给出同一行先两列合并、再各拆分一列的输入与答案。`examples/guide.hum` 在该三行算例外加上同类型声明和终止，期望的谱系是 {1,2} · 3 · 3 · 4 · 4。命令手册的诊断表规定交换数目和合并类型。[官方算例](https://www.humdrum.org/guide/ch05/) · [语法诊断](https://www.humdrum.org/tool/humdrum/)
- humlib 通过 token 跳转与拆分后的子声部标识表达声部连续性。本工具输出节点间的父边，另带每个节点的起始来源集合，方便按初始声部查询。[humlib 类文档](https://humlib.humdrum.org/doc/class/)
- Verovio 的公开示例包含莫扎特 K.280 第一乐章的两个谱表与力度层。`examples/mozart.krn` 节录该示例第一小节的三个数据行和小节线，保留原令牌，另附标题、解释和终止行。提取 root 2 可将高音谱表和弦对回其所在字段。[Verovio 示例及完整谱入口](https://book.verovio.org/toolkit-reference/input-formats.html#humdrum)
- [变宽手算和错误用例](tests/test_spine.py) 对照真实生成的节点、父边和原始坐标。[V0 脚本](evidence/v0_probe.py) 与[原始输出](evidence/v0.txt) 记录核心未知的最小验证。[V1 测试原始输出](evidence/v1-tests.txt)、[谱系图数据](evidence/v1-trace.json)、[真实曲谱提取](evidence/v1-mozart.tsv) 可独立重跑。

## 迭代凭据

负责人在同一 Linux 环境使用 Python 标准库执行各阶段实验。V0 以不可变输入序号验证交错路径的输出宽度、次序和两根合并；V1 加入逐行解析、图和导出命令。V1 的源文件散列对应被冻结的提交 `76cbe77`。V2 按[独立首审](reviews/root.md)复现混排行及管道 BOM 异常，保存[改动前四项失败](evidence/v2-before.txt)和[修复后七组通过](evidence/v2-after.txt)。文件与标准输入采用同一 UTF-8 BOM 处理，数据字段开头的 `*` 或 `!` 定位到错误列，字段中间的标点原样保留。

V3 用非递归父边遍历增加单个原始字段的反向来源查询，逐条核对三份示例全部数据字段的正向、反向根集合，另检验三步移列和越界坐标。[11 组测试原始输出](evidence/v3-tests.txt) · [输入节录、作者与许可](examples/SOURCES.md)

实现入口为 [spine.py](spine.py)，输入见 [examples](examples)，结果见 [evidence](evidence)。批次 20261202-386df166，槽位 P06，C 类，负责人 /root/p06。
