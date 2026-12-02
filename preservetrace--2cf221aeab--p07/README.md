# Preservetrace · 数字保存履历查询

一盘馆藏玻璃底片的数字母版在什么时候生成，由哪台设备执行？Preservetrace 把分散在 PREMIS 3 或 METS 内嵌 XML 中的对象、事件、代理串为可检查的履历。每条引用指向原文件及实体序号。跨包查不到的实体和标识符碰撞会随结果交付。

## 试用

需要 Python 3.9+，仅标准库。进入本目录运行：

```sh
python3 preservetrace.py --strict --trace object barcode 017 examples/catalog.xml examples/events.xml
python3 preservetrace.py --format csv examples/*.xml > preservation.csv
python3 preservetrace.py --strict examples/events.xml
./verify.sh
```

第一条用条码别名找到 TIFF 母版，再找到 2026-03-17 的 capture 事件、底片与采集设备。第二条写出可重读的完整 CSV。第三条单独检查事件移交包，输出三条未解析引用并返回 1。示例由本项目原创。[完整查询输出](evidence/trace.json)

## 追溯两代来源

```sh
python3 preservetrace.py --trace object local access-jpeg --direction upstream examples/catalog.xml examples/events.xml examples/derivative.xml
```

访问 JPEG 的上游依次为迁移事件、TIFF 母版、捕获事件与底片。以 `glass-negative` 为起点，改用 `--direction downstream` 可逐步查到两个后代。每一步均附原始标识符、声明节点、字段序号和原始角色，图分叉时列出所有可达证据。跳数仍按声明计，两代关系通常需要四跳。

有向模式仅沿事件明确声明的 `source` 和 `outcome` 精确词值遍历。未标角色与其他词表可用默认双向模式查看；歧义引用只列候选。无结果只表示在输入与跳数范围内没有相应声明。多个输入/结果只证明参与同一事件；工具不能据此区分其中哪些比特被派生。[两代查询实测](evidence/upstream.json)

## 读结果

- 查询键由实体类别、标识类型、标识值组成。大小写有意义，元素值去除首尾空白。对象可以有多个等价标识。查询有多个匹配时错误退出，列出全部出处。
- 节点形如 `examples/catalog.xml#2`，序号是该文档中支持的实体按出现次序从 1 计数。`declared_by`、字段名、字段的 `occurrence` 是每条证据的定位符。`candidates` 显示引用候选。只有唯一命中会被遍历。
- `--trace KIND TYPE VALUE --hops N` 遍历声明和反向证据，展示 N 跳内的关联；代理作为叶子，避免把使用同一软件的无关馆藏串到一起。默认 4 跳，0 只显示起点。图的距离按声明跳数计算。`roles` 保留源文件原词，缺少角色时为空列表。查询展示关联，事件不当然意味着衍生或成功。
- `--format csv` 内含 entity、link、diagnostic 三种记录；数组/对象列采用 JSON 编码，可用 csv.DictReader 再 json.loads。JSON 直接输出相同证据。两者均写标准输出，输入错误写标准错误。默认有效报告返回 0，`--strict` 存在诊断时返回 1，输入或查询错误返回 2。
- 数据范围是 PREMIS v3 object/event/agent；支持对象反向 linkingEventIdentifier 和事件的 linkingAgentIdentifier / linkingObjectIdentifier。仅处理 PREMIS 根/实体或 METS xmlData 中的直接 PREMIS 内容。多值和未识别角色保留。不会补猜 METS FILEID/ADMID 间接关联、格式验证、文件完整性、真实性或时钟同步。输入须能放入内存。不使用网络，不回写源文件。

## 需求、取舍与验证

Archivematica 的 AIP 将对象、事件与代理分散记录；馆员需要确认特定对象对应的事件与证据。使用标识域可区分同值的本地编号，用歧义候选取代猜测。工具验证输入给出的关系；节省多少人工检查尚无用户测量。三个参照、查重与验收约定见 [DESIGN](DESIGN.md)。

- [PREMIS 3 权威资料](https://www.loc.gov/standards/premis/) 确定数据模型；实读 LOC 示例 1，得到七对象、一事件、三代理、三条已解析链接。[独立样例网址、校验值与实测](evidence/loc-sample.json)
- [Archivematica 的 PREMIS 实务](https://www.archivematica.org/en/docs/archivematica-1.17/user-manual/metadata/premis/) 给出 METS 封装、多个代理和规范化事件的真实流程。实际输入中的关系可能仅由容器表达。
- [METS Reader & Writer](https://github.com/artefactual-labs/mets-reader-writer) 支持完整 METS 生成。其 production-aip-mets-file.xml 使用 PREMIS 2.2；本工具识别此版本缺乏支持并以错误退出。所有实现、样例与测试为本项目原创，仅将外部资料用作参照，不附第三方源码。
  
[可执行验收](verify.sh) · [阶段与剩余范围](STAGES.md)
