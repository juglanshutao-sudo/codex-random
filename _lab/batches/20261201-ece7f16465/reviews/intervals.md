# P12 时段语法独立评审

评审时间为 2026-12-02 UTC。任务路径为 `/root/review_intervals`，职责为 P12 的主流程、Allen 语义、搜索正确性与上下界、冲突证据和反例复现。本人未参与项目实现。初审绑定 `76389c7ed24d663e77321f7fb5fca9389cff4e28`，使用 `/tmp/ece7-audit/interval-v1/interval-verdict--ece7--p12/` 的只读源码。实际阅读 algebra.py、network.py、model.py、verdict.py、benchmark.py、test_interval.py、README、迭代记录、三份输入及生成的报告。运行于 Linux x86-64、CPython 3.12.14；个人枚举器使用 NumPy 及 lxml，设置 `PYTHONDONTWRITEBYTECODE=1`。复验脚本与初审日志在 `/tmp/ece7-review-intervals/audit.py`、`v1.log`。项目运行仅依赖 Python 标准库。

## 可复核结果

- 直接解析 Alspaugh 原文表 4a 中的十三列和十三行，按该表的 full 和 concur 定义展开。与程序生成的 169 个组合单元逐格相同，实际有 27 种输出集合。另以十三个端点谓词在八个秩上分类，核对 13 种逆关系。核读 W3C 的 proper interval 定义、before 和 meets 区分；qualreas 文档覆盖路径一致、单关系标号及区间与点的混合网络。这里对 qualreas 的比较限于公开文档。表 4a 的缓存 SHA-256 为 `2cb2a860d66b2ad009f7f9fa46eea9a9bbe944a185fb785e69f935606dadbb14`。[Alspaugh 表 4a](https://ics.uci.edu/~alspaugh/cls/shr/allen.html#BasicCompositionsTable) · [W3C 时间本体](https://www.w3.org/TR/owl-time/#topology) · [qualreas 文档](https://github.com/alreich/qualreas#an-example-of-temporal-reasoning)
- `python -B -m unittest -v` 的 8 项通过。分别运行 `python -B verdict.py examples/NAME.json`，broadcast、conflict、pc-trap 三份标准输出与随附报告逐字节相同，退出码依次为 0、1、1。播出报告重开验证 3 条原约束，另以个人端点谓词逐条核对。四区间在八个秩上的 614,656 个赋值中恰有 192 个符合这个播出例。
- 独立枚举所有 28⁴ 个非退化区间赋值，按六对关系压缩为 23,917 个定性场景，保留原始计数。固定种子 73631 造 450 张四区间网络，包含反向、重复约束、自环、空集与全集。210 张有模型，240 张在传播时发现无解。全局判断与枚举逐例一致，成功见证逐约束成立。每次收紧都按外部组合表重算并逆向写回，2,956 条轨迹的前值、前提、候选、交集、源 ID 集一致；240 个局部冲突的最终来源子集单独取出，模型数均为 0。
- conflict 的三源为 air-claim、handoff、release。只用该三源，模型数为 0；从三源中依次移除这三项之一后，模型数分别为 3,528、3,528、1,960。证明这个样例的三源子集已经不可再删，一般输入的来源集合仍可能包含冗余条件。
- pc-trap 的六条边传播后仍各有两个候选，`--propagate-only` 退出 0 并给出 not_checked。独立穷举模型数为 0。预算从 0 到 40 逐值运行，0…36 均退出 3，visited 等于预算、pending 大于 0；预算 36 剩余一项。37…40 均退出 1，实际访问 37 个节点。逐分支核对候选集、父子关系和祖先的原子选择。18 个内部节点覆盖当前域的全部原子，19 个标记 strict_cycle 的叶子，其祖先原子单独施加到无约束区间上均无可行端点。对四个区间的 24 种置换并反转部分边，搜索访问 33 至 47 个节点，复核 490 个叶子，全部无模型。原例依次删掉 c01、c02、c03、c12、c13、c23，各留下 112、112、92、220、121、148 个模型，程序分别给出有效见证。
- `python -B benchmark.py` 也通过。8、16、32、64 节点链均在 1 个搜索节点构造见证；64 节点链有 2,016 个收紧步骤，本次闭包约 0.051 秒。预算仅计精确搜索节点，读入、传播、轨迹存储与打印均在该上界之外，README 已说明。

## 需要处理的问题

1. **中等，管道与文件的 UTF-8 合同不一致。** 用 `python -c 'import sys; sys.stdout.buffer.write(b"{\"intervals\":[\"\xff\"],\"constraints\":[]}")'` 产生输入。按文件名传入时退出 2；原样送给 `python -B verdict.py -` 时退出 0，并在输出的 witness 键中写入孤立字节 FF。另用 ASCII 文件 `{"intervals":["\ud800"],"constraints":[]}` 获得 UnicodeEncodeError 回溯和退出 1，与无解退出码相同；改成 `\udc80` 后退出 0 并输出字节 80。这会令保存的 JSON 报告无法作为 UTF-8 重开。verdict.py 的 load 对 stdin 使用文本流的默认解码，输出使用 ensure_ascii=False；network.py 接受包含孤立代理码位的名称与 ID。建议让文件和标准输入采用同样的严格 UTF-8 解码，并给孤立代理码位明确的输入错误；保留成对代理和普通非 BMP 字符的正常往返。复验需要覆盖变量名、约束 ID、文件以及管道。
2. **中等，空报告路径会跳过见证核查并报告求解成功。** 可从项目目录运行 `python -B verdict.py examples/broadcast.json --check-witness ''`。实际退出 0，输出有 global 和新 witness，没有 valid、checked、violations。脚本中的空路径变量会把未核查的文件当成成功。verdict.py 以参数的真值分流。建议按是否提供了选项判断，并让空的报告路径按输入错误退出 2。
3. **中等，负结论缺少供交接人重开的核验入口。** 使用 `--check-witness evidence/pc-trap.json` 或对随附的 conflict 报告做同样操作，均退出 2 并提示 requires a witness object。V1 文档准确说明该命令的正见证职责；限制集中在无解报告的交付。现有精确树回归对无子节点只核对 strict_cycle 字符串，未独立检验其祖先约束真有严格环。建议支持以原网络为依据重开局部与精确无解证据，验证原子域的来源、每个分支的完整覆盖、祖先索引、独立判定的不可实现叶子。可用删去原始 c23 后的有效见证 A=[0,3]、B=[2,5]、C=[1,4]、D=[0,2] 检验旧证书会被拒绝；另以缺一个子节点、将整树替换成“根有严格环”的孤立叶子、伪造最终 sources 测试。初审所验的原始两份无解报告内容正确。

**初审结论。** 通过已声明的 Allen 运算、路径闭包、精确搜索及预算边界；保留上述两项 CLI 错误与负证书交接差距，待固定新提交后按相同输入独立复验。
