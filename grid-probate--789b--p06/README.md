# Grid Probate · 填字谜交件核验

编辑收到 Across Lite 的二进制交件后，可以用 Grid Probate 查三件事：文件里的校验值是否吻合、每条提示实际排在哪一横或哪一竖、出错范围靠近棋盘、文本还是附加数据。报告可随稿保存，SHA-256 将报告关联到收到的那一份原件。

## 运行

需要 Python 3.9+ 的标准库。实测环境为 Linux x86_64、Python 3.12.14。自带三份由另一款填字软件库写入、重新打开的谜题。以下命令在项目目录运行。

```sh
python3 grid_probate.py samples/corner-1.3.puz
python3 grid_probate.py samples/corner-2.0.puz --json -o audit.json
python3 -m json.tool audit.json > /dev/null
bash verify.sh
```

演示的首行是黑格、1 号格、2 号格。1 横的第 2 格与 2 竖的第 1 格相交。人读报告显示为 `2=2D[1]`。行、列、词内位置从 1 开始，文件偏移从 0 开始。查某条提示时，JSON 的 `clue_offset` 指向它在原文件中的第一个字节。[运行输出](evidence/demo.txt) · [完整 JSON](evidence/demo.json)

## 编辑流程与约定

1. 交件先运行一次。退出码 0 表示声明范围内的检查均通过，1 表示数据有错误，2 表示参数、文件读写或输入大小超限，3 表示已识别的范围或资源限制。有关评分请读取 `status` 和 `findings`。
2. 若校验失败，可以同时看到头部的存储位置、存储值与按原始字节重算值。每一校验的 `resolved_ranges` 统一给出原文件半开区间。兼容字段 `regions` 在核心校验中引用顶层 `byte_regions` 的名称，在扩展校验中内联区间；掩码字段的两个位置依次保存低字节与高字节。偏移是字段位置，具体哪一个输入字节被改动仍需交件双方比对。
3. 结构完整时，校验错误仍会保留提示地图；提示数偏离棋盘推导数量时保留原提示和槽位，暂缓把两者逐一配对。普通文件会比较玩家棋盘与谜底的黑格位置。
4. 用 `--json -o 文件` 保存全报告。导出经同目录临时文件替换，程序拒绝导出到输入文件或其别名。打开 JSON 后可按 SHA-256 关联原件，按角色、格号、块代码筛选。

## 机制与承诺

读取签名前导、52 字节头、两张棋盘、NUL 分隔字符串和长度定界的扩展。整体、CIB、四组掩码、每一扩展的 16 位滚动校验独立比较。非空元数据含结尾 NUL，提示跳过结尾，旧版本另有备注例外。首格同时开启两词时按横后竖分配提示；每个词保存双向交叉位置。结构截断时保留此前取得的诊断。

GEXT 给出圈格，GRBS 的非零字节减一后按 RTBL 的显式整数键查找，能核验稀疏键、重复定义与缺项。其他四字节可打印代码检查外层长度、负载校验与结束字节。普通锁题只核验存储字节与几何，作者未提供的谜底无法在此验证。diagramless 或未知类型会得到范围提示。1.x 文本按 Latin-1，2.x 按 UTF-8，2.x 棋盘限定单字节 ASCII。对 1.2、1.3、2.0 有固定样本。该格式来自社区逆向，尾部私有附记可能触发严格错误。单份输入上限 2 MiB，扩展上限 4096。碰撞可能导致改动通过 16 位校验，参照哈希需要另行保存可信原件。

验收覆盖三版同谜对照、首格横竖同号、棋盘与提示单字节变化、扩展含内部零、所有截断前缀、字符编码错误、导出重开及拒绝覆盖输入。V1 的主要不确定性是历史出版工具的边缘行为和少见扩展的语义。

## 需求与三个参照

- Crossword Studio 的导出文档给出从文字格式进入 Across Lite、另存为二进制交件的流程。软件可在导出时提示未完成线索及修改过答案的条目，说明编辑交接是实际存在的操作。[制作流程](https://www.crossword-studio.com/helpContent/export.html)
- **puzpy** 是本项目的独立写入与读取对照。其掩码拆为四项，1.3 开始将备注计入，编号结合格子形状推导。我们保存通过同一样本的数值、各部分的边界与失败后可用的映射。它覆盖更广的写回、锁题与填题行为。[源代码](https://github.com/alexdej/puzpy/blob/v0.7.0/puz.py) · [社区格式说明](https://github.com/alexdej/puzpy/blob/master/FileFormat.md)
- **puz.rs** 将元数据、棋盘、扩展解析结果与校验警告用于程序接口和 JSON；其取向提示编辑即使发现校验问题仍需要其余材料。本项目额外投射文件偏移及交叉位置。未进行 Rust 运行时或性能对照。[项目说明，MIT](https://github.com/mwln/puz.rs)
- **XWord** 向填题者呈现横竖提示、长文本、rebus 与 diagramless 交互，也会容忍部分校验异常。Grid Probate 的文字报告使线索顺序与每个交叉位置可归档，覆盖范围限于普通题的线索地图。[使用指南](https://mrichards42.github.io/xword/acrosslite.html)

## 来源、交付与审查

负责人为批次 20261201-789b5e3a 的 P06。项目代码、原创小谜和文字采用随附 MIT 许可。开发及核验使用 Python、Bash、外部 puzpy v0.7.0（MIT）。三个小谜共用作者原创的格局、提示和文本，使用 puzpy 写入并重开。上面链接的其他文档与程序仅供查阅，许可归原作者。工具默认运行与核验均无需 puzpy。若要重制样本，可在另一个安装了 `puzpy==0.7.0` 的环境运行 `python3 samples/generate.py /tmp/grid-probate-samples` 并与留存的 SHA-256 比较。

[迭代与限制](evidence/iterations.md) · [原始运行日志](evidence/verification.txt) · [独立写入器输出](evidence/oracle.jsonl) · [提交审查的文件指纹](evidence/v1.sha256)。独立评审状态记录于 [project.json](project.json)。

## 从字节定位到提示

比较过两个交件后，可将有差异的文件偏移直接送入 `python3 grid_probate.py samples/corner-1.3.puz --offset 98 --offset 18 --json`。98 属于 1 横提示，同时计入两种校验；18 是校验存储位。提示的 NUL 计入字段范围，但没有计入文本滚动和。可重复传入偏移，报告保留原文件 SHA-256。[真实查询](evidence/offsets.txt)

[查看独立审查、修订和复验记录](REVIEW.md)
