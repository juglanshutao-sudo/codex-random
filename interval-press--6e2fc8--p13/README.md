# 区间码印机 · Interval Press

把文件压成一段可解码的整数算术码，用逐字节轨迹回答「这个位为什么此时才写出？」。这是压缩系统学习者可带走的 Python 命令行实验。归档自带码本，一个文件足以恢复原始字节。

## 一分钟试印

在本目录运行，使用 Python 3.9+ 标准库。示例输出写到临时目录。

```sh
d=$(mktemp -d)
python3 -B press.py pack examples/ticket.raw "$d/ticket.ipr"
python3 -B press.py inspect "$d/ticket.ipr"
python3 -B press.py trace "$d/ticket.ipr" "$d/ticket.jsonl"
python3 -B press.py unpack "$d/ticket.ipr" "$d/recovered"
cmp examples/ticket.raw "$d/recovered"
cmp examples/ticket.ipr "$d/ticket.ipr"
python3 -B -m unittest -v
```

原作票样是十个字节 `BACABACABA`。三个字节 A/B/C 的权重是 5/3/2。第一个 B 把区间从 [0,65535] 缩到 [32768,52427]，整个区间落在上半部，因此写出 1。第 3 个字节 C 的新区间跨过中线，连续两次 E3 暂缓写位。查阅完整轨迹可跟到这些位实际落在什么位置。算术载荷仅用 16 位，加上 19 字节头、9 字节码本和 4 字节尾，整份归档占 34 字节。[原始票样](examples/ticket.raw) · [归档](examples/ticket.ipr) · [逐步记录](examples/ticket.jsonl)

## 可执行契约

- `pack INPUT OUTPUT` 按输入字节的静态频数确定唯一编码，空串、单字符和全 256 字节都受支持。最多 1 MiB，整份输入和结果保存在内存。固定模型不利用相邻字节的相关性。
- `unpack INPUT OUTPUT` 核验外层 CRC、字段、原文 CRC、模型和终止编码后原子替换目标文件。无效输入返回 2，诊断写到标准错误。CRC 用于检测意外损坏，不提供身份认证。
- `inspect INPUT` 执行完整校验后输出 JSON，含字节与权重、载荷位长及头尾开销。
- `trace INPUT OUTPUT [--start N --count K]` 生成 JSON Lines，可逐行解析。下标从零计数，每次最多 4096 个符号，默认 32。位区间与请求窗口均为左闭右开。归档内整数算术区间为两端闭合。每次 E1/E2 写出一个确定的位，随后按 `opposite_copies` 写出相反位。E3 只累加待写数。
- 输出经同目录临时文件和 `os.replace` 发布。相同输入、精度和程序产生完全一致的归档及轨迹。格式只存一个字节串，无路径、文件属性及文件夹。

## 从整数区间到文件

设闭区间宽度为 `R = H − L + 1`，符号的累积频数为 `[a,b)`，总数为 T。两端依次为 `L + floor(Ra/T)` 和 `L + floor(Rb/T) − 1`，计算使用同一个旧 L。E1、E2、E3 分别在下半区、上半区或中间半区成立，依此次序判断。扣除 0、32768 或 16384 后，两端乘二，上端再加一。在任一规则都不成立时区间宽度大于 16384，以此为模型总权重上限，正权符号总能获得非空子区间。编码终止时再挂起一位，依据 L 所在的四分区写出决定位和待写反位。解码器用 16 位预读，载荷用尽时补零，通过已声明的原始长度终止。

IPR1 采用大端整数和高位在前的位序。头为 `4s B I I H I`，字段依次是 ASCII 魔数 IPR1、精度 16、原始字节数、载荷位数、码本项数、原文 CRC32。每个码本项为 `B H`（字节、正权重），依字节升序。其后是向上取整到字节的载荷，尾部低位补零，最后 4 字节是此前全部字节的 CRC32。加载器拒绝多余尾随数据。原始数据超过 16384 字节时，先为每个出现的字节保留权重 1，将剩余权重按原频数配额取整，再按余数从大到小分配，同余数优先较小字节。由此频数缩放仍可重演。

## 验证与参照

使用有理数在原始 [0,1) 坐标中追踪叶区间的独立判据。它既不读取位，也没有延迟输出队列。对 5/8/16 位状态、长度 0–5 的所有三元串，要求码字代表的整个二进制小区间都落在预期叶内。另为 5 位状态建立 81 个四字符叶区间，按 256 个八位前缀逐个反查解码结果。测例还覆盖 300 次连续 E3、最大单一字节文件、256 字节字母表、截断、比特翻转与重新计算外层 CRC 的畸形包。[测试源码](test_press.py) · [实测结果](evidence/v1-tests.txt)

通过网页阅读的四个参照均查于 2026-12-01。实现、票样、测试和轨迹均为本项目原创，外部论文和程序未随包分发。

| 参照 | 对照位置和本项目取舍 |
|---|---|
| [Witten、Neal、Cleary，1987，图 3](https://www.cs.ucf.edu/courses/cap5015/p520-witten.pdf) | 核对了半区移位、居中延迟位与最后的两位判定。文中的示例有 EOF 符号并更新模型，本项目以长度停机、固定整份码本。|
| [Project Nayuki 的 Python 参考实现](https://github.com/nayuki/Reference-arithmetic-coding/blob/master/python/arithmeticcoding.py) | 核对闭区间与整数逆映射。它提供可变精度的通用编码核心，终止例程写一个 1；本格式确定 16 位寄存器，保留可检验的唯一化终止。|
| [Langdon，1984，An Introduction to Arithmetic Coding](https://www.cs.cmu.edu/~aarti/Class/10704/Intro_Arith_coding.pdf) | 文章以嵌套区间解释序列与一个数的关系，区分模型与编码器。这里的独立判据直接在全局有理区间上做核验，格距会随整数重整而变。|
| [RFC 1952，§2.3.1](https://www.rfc-editor.org/rfc/rfc1952) | 借鉴 GZIP 对原始长度与校验的透明描述。这里保存精确的位长、稀疏静态表和第二个容器校验，文件有独立魔数。|

类别 G，负责人 `/root/p13`，目录 `interval-press--6e2fc8--p13`。重点突破为 E3 跨符号延期与有限终止的外部可核验性。命令行、Python 和标准库 unittest 构成完整运行环境。[阶段记录](evidence/stages.md)
