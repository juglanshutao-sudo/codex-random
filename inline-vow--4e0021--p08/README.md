# Inline Vow · 翻译交接前的内联代码核对

给本地化工程师。读取一份 XLIFF 2.0 双语文件，按文件、单元和片段输出译文中的占位符、格式对、复制来源以及需要人工处理的问题。每个单元独立编号，因此另一个单元中同名的占位符不能补回这里漏掉的参数。

## 工作范围与验收

项目 20261201-heliograph-4e0021-P08 由 /root/playlist 独立负责，目录 inline-vow--4e0021--p08。交接假设为译文从给定原文新建。OASIS §4.7.7 对修改既有译文另有规定，那种判断还需要修改前的译文。检查针对内联代码结构，不评估译文质量。

按单元拼接带片段位置的事件流。将成对的 pc 和 sc/ec 统一为开始与结束事件，检查 end 的 startRef、复制的 copyOf 和源代码 canDelete/canCopy/canReorder 约束。独立端点带 isolated=yes 时保留方向。非重排 ph 序列内部顺序不能改变，整组可移动。结果分别标出已核对、违规与证据不足的单元。

验收样本须覆盖必需占位符丢失、默认可删除、两组合法互换、组内逆序、格式在译文中移动、独立单元 ID 重用、开闭端跨片段、错误的 startRef、合法与禁止的复制。缺译、未实现的内联结构、损坏的 XML 与重复 ID 均不得产生成功退出码。示例文件和脚本均为本项目原创。

## 依据与已有流程

2026-12-01 查阅下列公开资料。Okapi 的 QA 流程报告翻译单元间的标签差异，也可检查标签顺序。Angular 的真实序列化测试把加粗渲染成 pc、插值渲染成 ph。由这些工作实践推断，交接人员可以用源约束和可定位的事件记录检查问题；未测量实际节省的工时。

- OASIS 2014-08-05 标准 §§4.7.2、4.7.7 与 4.8.2 给出可变表示、编辑许可及片段次序。本文工具实现其明确列出的子集。[XLIFF Version 2.0](https://docs.oasis-open.org/xliff/xliff-core/v2.0/os/xliff-core-v2.0-os.html)
- Okapi 将核对作为批量流水线的一步，支持查阅潜在错误。其页面描述 QA 选项，没有给出本报告的逐代码来源证据。[Quality Check Step](https://okapiframework.org/wiki/index.php/Quality_Check_Step)
- Angular 的序列化测试包含嵌套样式和插值的实际示例，提供实践参照。通用 XLIFF 的操作约束还需独立核对。[Angular XLIFF2 serializer tests](https://raw.githubusercontent.com/angular/angular/main/packages/compiler/test/i18n/serializers/xliff2_spec.ts)

## 快速使用

只需 Python 3.10+ 标准库。在本目录运行，所有报告写入标准输出。原文件只读。

```sh
python inline_vow.py examples/handoff.xlf
python inline_vow.py examples/needs-attention.xlf
python inline_vow.py examples/handoff.xlf --json > handoff-report.json
python -m unittest -v
```

第二条命令预期返回 1。其余命令预期返回 0。程序返回 0 表示全部单元通过这个子集，1 表示发现违规或待核事项，2 表示文件无法读取、解析或识别。JSON 的 summary 按单元计数；每条诊断位于其 file 和 unit 下，含 segment、side、code 及规则 ID。省略片段 ID 时以从 1 起的 [序号] 定位。streams 中列出每个事件的 XML 表示、许可与出处，lineage 显示保留、许可删除及明确的复制。若代码流无法构造，报告保留首个结构问题，然后检查下一个单元。

## 覆盖边界

| 输入或操作 | 报告行为 |
| --- | --- |
| OASIS 2.0 file/group/unit/segment 及有显式 target 的 ignorable | 逐单元处理；按显式与隐式 target 顺序重建译文；结构不完整时给出错因 |
| ph、pc、sc/ec、跨片段及 isolated 端点 | 按逻辑事件与文档位置核对；检查配对、身份冲突与不允许的交叉，支持 pc 与 sc/ec 等价表示 |
| 原文禁止删除、禁止复制；无原始数据的直接 copyOf | 报告 REQUIRED_MISSING、COPY_FORBIDDEN 或许可操作；原始数据指针必须在所属单元中存在 |
| firstNo 后接 no 的连续 ph 组 | 组可整体移动。缺失和逆序分别报告；组中插入其他代码时转人工核对。跨度上的非重排组暂列 review |
| 新增且缺少明确复制来源、源端已含 copyOf、链式复制、不明确的片段迁移、编辑提示或原始数据引用变化 | 列为 review，并指出触发原因 |
| 缺译、受注释或扩展影响的行内元素、行内扩展属性、子流 | 列为 review。可用模块元数据与外部 skeleton 不参与判定 |
| 普通显示文字、disp/equiv、语言质量、原始格式重建、完整 XML Schema 约束 | 不在核对范围；上游格式校验与实际回写仍有独立作用 |

数据文件限制为 16 MiB，XML 深度上限为 128，不接受 DTD。sc/ec 的 canOverlap 默认 yes，pc 默认 no。表示转换时，若这项有效许可改变，即使本次未发生交叉，也标为待核。每个代码的位置由来源单元内的身份与角色给出；单位间及文件间不合并。第一版中，多个新代码共享 dataRef 时无法仅凭新 ID 确定其原型，因此将没有明确 copyOf 的新增代码交给审核人员。

## 实录与复验

[V0 最小探针](evidence/v0_probe.py) 对同一逻辑跨度的两种表示逐事件比对，正确找到移至下一片段的结束事件。[实际输出](evidence/v0.txt)

V1 加入源与译文的完整命令行处理、片段排序、重排组、复制与缺失判断、逐单元报告。正常示例的四个单元通过，问题示例含四个违规单元与一个缺译单元。10 个测试覆盖 24 种四代码排列、等价表示、允许及禁止的交叉、重复 ID、片段乱序及损坏的输入；用 CPython 3.12.14 运行。[正常报告](evidence/handoff.json) · [问题报告](evidence/attention.txt) · [测试实录](evidence/tests.txt)

下一次需比较附带 originalData 的新代码。唯一匹配和多个相同数据引用的候选需要各自保留可追溯的证据；目前统一转人工处理。所有脚本、样本、生成报告均为原创，按 [MIT 许可证](LICENSE) 分发。Python 运行时由使用者提供。
