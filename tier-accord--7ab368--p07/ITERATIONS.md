# 交付记录

## V0 · 字段分歧可行性

在三份真实 EAF XML 格式的原创样本中提取同一基础注释的正文和结束槽。预期整条覆盖会丢掉另一人独立修改的字段；通过共同祖本分别比较应能指明分歧位置。`python evidence/v0_probe.py` 输出 [两行实测值](evidence/v0.txt)。正文分歧返回 REVIEW，时槽自动收下 B 的 950 ms。该探针没有处理父节点、符号顺序及新增同 ID。

## V1 · 可重演的三方合稿

增加 XML 层图、分支内 ID 改写、字段与实体裁决、合并后约束复核、整组关系修复及回读后交付。SHA-256 绑定自包含 case 的原始 XML。选择 A 的正文后，三个主区间及 4 个分词保留。[初始 case](evidence/initial.case.json) · [裁决后带来源的交付](evidence/publication/)。

执行 `PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v`。首次跨进程重放揭出属性次序随哈希种子变化，随后以排序后的属性序列输出。重新导出，并逐字节比对回放结果。[7 组通过的原始日志](evidence/v1-tests.txt)。删除父注释与修改子词需要实体和父引用两次决定；收短父边界加新增越界子项需要一次结构决定；分别验证保留 A 或 B 的影响。

额外执行 `python evidence/interoperability.py`，从发布方取官方 EAF 3.0 模式及 pympi-ling 1.71。三个输入与交付件均通过 XSD；pympi 确认数据、时槽、父引用及前驱。脚本及原始校验摘要均随附。[独立读回输出](evidence/interop-v1.txt)。

限制包括只支持显式整数时标、不能自动辨认注释重编号或媒体实际替换、结构裁决作用于报告列出的完整实体。当前主要样例覆盖 EAF 3.0，没有用 ELAN 桌面程序人工复听。真实录音、真实分支语料及长期档案兼容性尚未经现场验证。
