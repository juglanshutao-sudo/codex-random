# LoopLedger · 针织线圈生命周期追踪器

给出一个两针床 Knitout 小样，按源码行检查某针挂着哪些圈、它们穿过哪些旧圈、又在哪一行翻针或脱圈。仅需 Python 3.8+ 标准库。在本目录运行。

```sh
python3 loopledger.py examples/swatch.k --at 11 --needle f0
python3 loopledger.py examples/swatch.k > /tmp/ledger.json
python3 loopledger.py examples/misaligned.k
python3 -B -m unittest -v
```

第一条返回 f0 上的圈 4。它由第 9 行在 b1 用 A、B 一起形成，穿过圈 3、1、2，再在第 11 行从 b1 翻到 f0。第 12 行集入圈 5，第 13 行圈 6 同时穿过 4 和 5，第 14 行把圈 6 脱下。第三条演示报错，第 5 行 f3→b1 需要 rack 2，而文件设定 −2。输出含最后成功行后的针床和原始错误行，退出码为 1。

## 输入与模型

首行 `;!knitout-2`，建议紧接 `;;Carriers: A B`，正文允许空行和分号注释。使用 `-` 从标准输入读 UTF-8。新版本号和缺失载纱器表会产生提示。前后针编号可为负数。单个小数 rack 参数最长 128 字符，针索引最多 64 位数字。文件范围以一次可装入内存的小样为准。

| 操作 | 解释 |
| --- | --- |
| `knit + f3 A B` | 在指定针新建一个由两路纱合成的结构圈，所有旧圈成为直接祖先并离针。空针成圈提示检查起针。 |
| `tuck - b1 B` | 叠加新圈，已有圈继续挂在原针。 |
| `rack 2` | b1 与 f3 对齐。采用十进制精确值，非整数偏移时两根整数针无法翻针。 |
| `xfer f3 b1` | 两床对齐时整叠移动，目标针原有的圈保留。 |
| `drop b1` | 移去全部挂圈，并记录被脱下的圈及行号。 |

`knit` 无载纱器等同 drop，`tuck` 无载纱器保留当前挂圈。空翻针、空脱圈为可定位的提示；无法对齐、同床翻针、未声明载纱器、未知操作会在该行停止。输入限定于以上五条指令和 f/b 针床。对于带夹纱器、滑针床、split 或扩展指令的机器程序，须先提取符合该范围的小样。只建模结构圈和穿套关系，翻针列表沿用目标针旧 ID 后接来源 ID 的账本顺序，不能据此判定物理层的前后、纱张力或织物三维形态。

## 查询与数据

`--at N` 只执行至物理行 N（含该行，0 为初始状态），后续错误不会影响该前缀。省略 `--at` 时读至文件末尾或第一处错误。`--needle f0` 在该时刻返回现存 ID 及它们的全部祖先；看脱圈前的状态可指定 drop 的上一行。默认输出完整圈图和逐事件记录。所有输入问题保留现场，文件打开、编码、命令参数错误返回 2 并写入 stderr。

- `through` 是最后纳入的成功源码行，`state.rack` 为十进制字符串，`state.needles` 只列非空针。
- `loops[].parents` 给出图的直接入边，ID 随创建顺序递增。每个圈的 `moves` 保存翻针路径，`end` 为正在挂针的 null、被新圈穿过的 knit 或主动脱下的 drop。
- `events` 保存每条已执行指令的载纱器、针位、创建/转移/脱圈 ID。`messages` 含提示，`error` 含首个致命错误的代码、源码和行号。聚焦模式以 `focus.ancestry` 替代全图和事件。
- [完整示例输出](examples/swatch-ledger.json) · [第 11 行 f0 的局部图](examples/f0-line11.json) · [非法翻针现场](examples/misaligned-error.json)

## 设计依据与材料

2026-12-02 核对 CMU 规范和两个可视化项目。源码行定位对应了在线编辑器已有的“看某一行产生的针迹”操作。这里把它延伸成离线的逐圈生命周期和错误前状态查询。

| 参考 | 已有能力 | 本工具所需的差异 |
| --- | --- | --- |
| [Knitout 格式 v0.6](https://textiles-lab.github.io/knitout/knitout.html) | 定义机架符号、针位与操作语义 | 规范本身没有按输入小样执行后的逐圈报告。 |
| [Knitout Live Visualizer](https://github.com/textiles-lab/knitout-live-visualizer) | 文件或 JS 实时编辑、二维显示、源码行和针迹双向定位 | 文档展示交互查看；本工具导出持久 ID、祖先集合和每次位置变化供脚本检查。 |
| [Knitout Visualizer](https://github.com/textiles-lab/knitout-visualizer) | 旧版针织与翻针可视化页面，仓库在 2019-03-27 归档 | 仓库引导使用后继可视化器；在这里用不依赖浏览器的 JSON 表达结构。 |

Python 实现、测试和两个小样均为本项目原创，未引入第三方程序、图形或数据。上游规范历史说明 v0.4 重写置于公有领域；Live Visualizer 仓库标注 MIT，此处仅参考行为。复现命令、验收阈值和局限见 [迭代记录](ITERATIONS.md)。

## 从已离针的圈追查后果

```sh
python3 loopledger.py examples/provenance.k --loop 4
python3 loopledger.py examples/provenance.k --loop 4 --at 12
python3 -B evidence/compare_query.py
```

完整运行中，第 8 行形成的圈 4 穿过 3、1、2；第 12 行移到 f0，第 14 行被圈 7 穿过，第 15 行圈 7 脱下。到第 12 行为止，查询会显示圈 4 仍挂在 f0。按 ID 可在掉圈后追溯。输出列出全部上游祖先、沿后继成圈的 ID 链和末端位置；后继的其他父圈仅显示 ID。这个后继链表示穿套传递，不能据此断定哪些纱会意外脱散。[查询输出](examples/loop4-trace.json)

`trace.sources` 给出相关操作的原文和行号，翻针另带当时的机架值与设置行（初始 0 的设置行为 null）。凡行尾为 `;!source: ...`，同时返回原始生成器位置，便于追到生成 .k 的代码。输出是定位证据，所列行可能引用侧支和原本的圈 ID。完整重放请使用原文件。这个模式仅带有关联的提示，在输入错误处另附针床现场；若圈在指定前缀尚未形成，则返回 `found: false`、`query_error` 和退出码 1。
