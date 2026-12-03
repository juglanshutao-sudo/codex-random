# OpenAAC 输入样板

上游均固定于 open-aac/obf 的提交 9a143b485904293c995fcc8c28d7bbf6a018c2b5。复盘输入的时间和目标由作者构造。

* links-root.obf 是 links.obz 中 boards/simple.obf 的逐字节副本。两枚按钮均为导航按钮，链接路径只作数据。文件 SHA-256 为 d3327de0bf896214947cf4fc1153a9050d0fe2dc2516fced0221449002f566f5。[上游包](https://github.com/open-aac/obf/blob/9a143b485904293c995fcc8c28d7bbf6a018c2b5/spec/samples/links.obz) · [上游 MIT 声明](LICENSE)
* actions-projection.obf 来自 lots_of_stuff.obz 的 boards/root_board.obf（原文件 SHA-256 89bdfb194972e0747340761425283d9c20f0bed388a6586a63288cb1be4591d6）。保留原网格、按钮 ID、hidden、文本、vocalization 及命令 :clear、+less，将导航目标替换为占位 ID，移除媒体、样式和其他元数据。上游板内署名 Brian Whitmer，标示 CC-By，投影作了上述改编。测试也实际运行过完整原文件。[上游包](https://github.com/open-aac/obf/blob/9a143b485904293c995fcc8c28d7bbf6a018c2b5/spec/samples/lots_of_stuff.obz) · [署名许可](https://creativecommons.org/licenses/by/)
