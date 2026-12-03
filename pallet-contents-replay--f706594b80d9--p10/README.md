# Pallet Contents Replay

装运扫描只有托盘号时，用装箱与拆箱记录回答“在这个时间点，哪些带序列号的箱或物品仍装在托盘上？”每个导出的序列号均附带从托盘到该物品的路径，以及路径上每次装箱的事件 ID。

## 第一次运行

需要 Python 3.9+，仅用标准库。进入本目录执行：

```sh
python3 replay.py examples/five-steps.jsonld \
  --pallet urn:epc:id:sscc:0614141.1234567890 \
  --at 2024-01-02T11:00:00Z --format tree
```

这是 GS1 实施指南五个操作的本地演练。08:00 装入 101 至 105 五箱，09:00 发运，10:00 收货并观察五箱，11:00 拆走 101、102，12:00 拆走余箱。截止时间包含该时刻的事件。上例树中应剩下尾号 103、104、105。

| 交付物 | 使用方法 |
|---|---|
| [部分拆箱清单](examples/partial-unpack.csv) | 将 `--format tree` 改为 `--format csv`，重定向标准输出到文件。每个叶节点占一行，路径和对应的装箱事件分别用 JSON 数组保存。 |
| [同一时点的完整审计](examples/partial-unpack.audit.json) | 使用 `--format json`（默认）查看覆盖时间、重复记录、诊断和事件流水。按清单中的事件 ID 找到来源文件与原事件下标。 |
| [三级装箱树](examples/nested-tree.txt) | 在上例换用 `examples/nested.jsonld`。三个箱共装 15 件，每件能追到装托和装箱两条记录。 |
| [9.6.3 收货观察](examples/receiving-9.6.3.jsonld) | 使用示例中的同一托盘号以及 `--at 2013-06-08T14:58:56.591Z` 查看已观察到的两个序列号、缺少装箱来源和数量级货物诊断。 |

处理自己的文件时，可以在命令中并列给出多个文件，例如 `python3 replay.py packing.json receiving.json --pallet '…' --at '…'`。文件均在本机读取。命令可从标准输出生成清单，诊断写入标准错误。建议先读 JSON 中的 `status` 和 `diagnostics` 再使用导出结果。

## 对比交接班前后两份清单

```sh
python3 -B compare.py examples/repack-shift.jsonld \
  --pallet urn:epc:id:sscc:0614141.1234567890 \
  --from 2024-01-02T08:00:00Z --to 2024-01-02T14:00:00Z
```

两个截点各有五件，期间出现过八个不同序列号。对比器在同一批文件上逐组重放两个截点间的事件，保留每个可见状态的变化。基线包含 `--from` 时刻已发生的事件，变化窗口为左开右闭。相同截点可用于复核同一清单。完整示例见[交接班输入](examples/repack-shift.jsonld)、[证据报告](examples/repack-difference.json)和[可导入表格的清单](examples/repack-difference.csv)。

| 序列号尾段 | 两截点及区间记录 | 证据应怎样读 |
|---|---|---|
| `going-out` | 只在起点出现 | `previous_path_edge_removed` 指向一条实际被删除的父子边。若卸下整箱，事件指明的是托盘和箱，箱中每件的离开由原有层级推出。 |
| `later-container`、`inner` | 外箱退出叶节点清单，箱内件首次进入 | 14:00 才有外箱作为父容器的记录。报告给出 `leaf_role_changed`、空的删除证据和该父事件。外箱仍挂在托盘上。 |
| `moved`、`new` | 一件从 A 箱转至 B 箱，另一件首次出现 | `path_changed` 保存前后路径、原装箱来源和当次增删的边。新增一行表示终点多一件可追溯的叶节点。 |
| `returns`、`temporary` | 一件移出后回装；另一件在期间装入又移出 | `left_and_returned` 与 `interval_only` 分别保留两次变化及其引证。 |
| `stable` | 两端都在，期间的可重建路径相同 | `unchanged` 只描述输入所覆盖的可见状态。 |

在命令末尾添加 `--format csv` 可将每个序列号导出一行。JSON 中 `items[].transitions` 按时间排列，每条 `changed_edges` 写出实际修改的父、子和事件；`evidence` 按事件 ID 提供原文件位置。若物品在托盘内改道后回到原路径，分类为 `same_path_changed_during_interval`。缺少某份装箱记录、观察先于装箱或数量级数据等情况会列入 `interval_diagnostics`。任一被检查的时点遭遇无法判定的关系，整份对比退出 3；即使后续修复，JSON 也会保留 `first_block`，CSV 不输出行。运行时间随区间内的不同时点数和可展开的托盘树大小增加，适用于本地文件批次。

## 如何解读

- **时间**。截点和 eventTime 均需带时区，最多支持 9 位小数秒。统一换算为 UTC，重排迟到或倒序输入。recordTime、文件顺序以及事件 ID 的排序都不能作为真实先后证据。
- **包含关系**。ADD 增加父子边。DELETE 删除指定边；当序列号和数量两组子项均为空时清空该父容器。拆走一个整箱保留箱内关系，移动一箱需要先解除原父关系，再建立新父关系。已有边重复 ADD 保留最早仍有效的来源。相同时间的等价重复 ADD 在证据列表中按 ID 稳定选取一个来源，完整流水保留两个事件。
- **观察与数量**。OBSERVE 保留当时看到的序列号。缺少相应装箱来源时单列诊断。发运 ObjectEvent 记录在流水中，货物组成沿用既有聚合边。数量或重量只进入诊断；混合事件中明确列出的序列号仍然有效。仅含数量的 DELETE 保留全部序列边。
- **清单单位**。每行表示输入记录能识别的最深一层实例。仅有箱级装托记录时，清单单位是箱。曾作为父容器的实例，以及标识为 SSCC 的物流单元，都按容器处理。已拆空的箱可留在树中。未知内容的 SSCC 会触发诊断。SSCC 的 EPC URN 前缀及 HTTP(S) 路径末端的 AI 00 / 18 位有效 Mod-10 数值均可识别。普通私有 URI 如 `/assets/00/part-A` 可作为叶节点；GS1 官方解析域名下格式或校验失败的 SSCC 会报输入错误。
- **覆盖**。`replayed` 表示已处理输入的序列号记录；历史缺口、平台外拆箱或漏扫仍可能改变真实货物。`qualified` 表示存在值得核对的记录，清单只列出有可追溯装箱来源的叶节点。诊断与流水覆盖整批输入文件，可能涉及同一文件中的其他托盘。
- **冲突**。`blocked` 时没有可发放清单。若目标树中出现环或一个节点同时属于多个父节点，JSON 给出冲突。这类结构按截点检查，后续有明确解除关系的事件即可消除。若同一 UTC 时点存在同一条边的增删冲突，或聚合记录带错误声明，则整批停止继续推断，保留待核对事件。该保守策略可能连带阻止无关托盘导出。
- **退出码**。0 表示完成（含 qualified），2 表示输入无效，3 表示有阻断冲突。阻断时 JSON 仍可用于排查，CSV 与文本树没有标准输出。空清单和没有证据是不同情况，详见 JSON 诊断。

## 支持的输入

使用 `type=EPCISDocument`、`schemaVersion=2.0`、`epcisBody.eventList` 的紧凑文档。普通 JSON 使用 EPCIS 字段名；JSON-LD 接受官方 2.0.0 上下文和附加命名空间前缀。重新定义字段、其他远程或局部上下文、XML、查询响应、错误声明合并及跨编码标识映射均在此版本范围之外。标识按输入 URI 完全匹配，调用方需提供实例级 ID。已知 EPC class/idpat 模式和无序列号的 GTIN Digital Link 会被拒绝。本工具聚焦成员关系，不承担全量 EPCIS schema 或标识注册校验。

重复 eventID 对应相同 JSON 对象时只处理一次，保留每份的原始位置；具有不同内容的同一 ID 会报错。无 eventID 时使用规范化 JSON 对象的 SHA-256 作为本地证据引用。文档中截止时间后的事件仅计入覆盖统计。判定是基于当前提供的文件重建事件时间线。

## 复核

```sh
python3 -B -m unittest discover -s tests -v
```

[研究依据与样本来源](evidence/references.md) · [阶段记录](evidence/stages.md) · [V0 原始探针](evidence/v0.txt) · [V1 测试结果](evidence/v1-tests.txt) · [官方原文件实跑结果](evidence/official-9.6.3-result.json)。[V1 独立评审](reviews/product.md) · [V2 修复验证](evidence/v2-tests.txt) · [V3 验证](evidence/v3-tests.txt) · [官方收货示例双截点报告](evidence/v3-official-9.6.3.json)。

[独立终验记录](reviews/README.md)列有评审者、修订前后的实测、所验提交及适用边界。
