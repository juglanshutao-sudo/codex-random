# P08 独立实用评审

评审人是本批 `/root/practical_panel`，未参与分类、排图、来源整理或原测试。审查 `06c5ff24` 的 P08 冻结目录，环境为 Linux、Python 3.12.14；用独立 CLI、JSON/XML 解析器、Inkscape 渲染并打开六件样品图。

## 实际核对

- `fieldcard.py modal examples/chelmsford.csv --json A.json --svg A.svg` 退出 0，重开 JSON，NS-051、088、134、188A 为 monzogranite，188B、029 为 syenogranite。SVG 可独立解析；850 像素宽渲染中三角顶点为 Q、左 A 右 P，六条编号和右侧样本登记可对应。该发表组仅覆盖 3a 和 3b。
- `counts examples/edges.csv` 退出 1 而保留全部 10 行；junction 及其十倍计数保留 8*、7*、3b、3a 四域，纯石英为 1a，两个错误之后的 after-errors 为 3b。作者 6 项测试全通过。
- 将已生成的六件 SVG 字节存档，另外创建一个目录作为错误 JSON 输出目标，再执行 `fieldcard.py counts examples/edges.csv --svg A.svg --json DIRECTORY`。退出 2，报 `Is a directory`，原 A.svg 与之前保存的字节已不同，原 A.json 仍是六件样本。

## P08-1 高 · 双文件导出失败时替换已有图，破坏归档一致性

`fieldcard.py` 的 `main` 先单独替换 SVG 后写 JSON。失败的后一步不恢复图，因此旧图卡和旧归档在可预见的路径错误下失配。用户收到失败状态后回到上次的结果，会把新数字标记对照到旧样本。负责人为 P08 作者。应预检目标、先备齐两份输出，出现发布失败时保护既有文件，避免遗留只成功一半的产物。复验覆盖两个已有文件、第二目标不可写或是目录与成功替换；比较失败前后原始字节。

**V1 结论为退回。** 未闭项 P08-1。实测用的是已发表模态数据，未转成原始矿物逐点计数，未验证实物薄片。
