# Replygrove · 本地邮件会话重建

从一个 Unix mbox 导出可追溯的会话森林。档案编辑者可以确认一封回信引用了哪封源信、定位缺失的中间邮件，并判断循环或重复 ID 怎样影响归档。正文始终留在本地原件，输出收录主题与线索头。

## 运行

Python 3.10+，只使用标准库。在本目录运行：

```sh
python3 -B replygrove.py examples/field-notes.mbox
python3 -B replygrove.py examples/field-notes.mbox --format json -o /tmp/field-notes.json
python3 -B -m unittest -v
```

示例由六封虚构邮件组成。#1 先于自己引用的 #3 出现，#4 重用了 #3 的 ID，#5 的回信声明会导致循环。树中两个根节点与一条标为 `[missing]` 的记录可直接对照完整输出。[会话树](evidence/demo.txt) · [完整 JSON](evidence/demo.json)

默认打印树；`-o` 原子替换指定的输出文件。JSON 的 `archive.sha256` 识别原件，`sources` 保存从 1 起的顺序号、从 0 起的 mbox 信封行字节偏移、主题、展开的原始线索头及解析出的标识符。`nodes` 标注实际选择的 parent、source 和每次支持这一连接的 source/field。`issues` 保存冲突关系与归属。缺信使用其原始 ID，缺 ID 或重复的实体信获得仅在本导出内稳定的 record 序号。可用以下命令从原件验证任一信封位置：

```sh
python3 -c 'import json; f=open("examples/field-notes.mbox","rb"); r=json.load(open("/tmp/field-notes.json"))["sources"][2]; f.seek(r["offset"]); print(r["ordinal"],f.readline().decode().strip())'
```

## 判读关系

1. 逐封登记实体，同一 ID 第一次出现的实体承接外部引用。重复 ID 对应的实体保留独立身份。ID 区分大小写。
2. 有有效 References 时，末项作为该信直接父项；其中每一对相邻 ID 提供推断关系。缺少有效 References 时，采用 In-Reply-To 的第一个有效 ID。原始头与备选项保留在 JSON 中。
3. 先处理所有实体给出的直接父项，再处理相邻推断。每类按原件顺序处理。一个子项只接受一个父项，冲突和成环申请保留在问题表。没有直接声明的实体可以从其他信的引文中获得一个可追溯的推断父项。
4. 根与同级项按登记顺序展示；缺信一直可见。支持折行、嵌套注释、带引号的本地部分和方括号域。历史注释插入到 ID 内部、国际化 ID 和主题推断不在语法范围内。解析器读取 LF 或 CRLF 的 Unix mboxo/mboxrd；正文里作为内容的行首 From 空格必须按该变体转义。具有未转义 From 正文的 Content-Length 变体需要先转换。

跨文件丢失的父项可能出现在其他月份；标注缺失仅说明该 ID 的实体未在本次输入找到。导出包含邮件标识符及主题，公开示例全部使用虚构资料。[参照与需求](docs/design.md) · [阶段记录](docs/iterations.md) · [真实输入实验](evidence/public-archive.md)

## 核对一条有争议的会话路径

运行 `python3 replygrove.py examples/field-notes.mbox --explain '<leaf@field.invalid>'`。此例中第 1 封邮件支持 leaf → branch，同时把 branch 挂到 gap 的推断被另一封邮件的直接声明取代。逐层输出会列出支持父关系的头字段、邮件序号和原件字节偏移，以及该路径涉及的冲突。添加 `--format json` 可保存机器可读的证据。缺失实体和重复标识的记录同样可查询。[示例路径](evidence/ancestry.txt)
