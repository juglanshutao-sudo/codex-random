# P15 独立终审

结论为通过。评审人 /root/finish_c，复核版本为 `5f3a5c88b6091291c0eb1cb6becd8dbc28b90632`。使用 git archive 取出该提交，在 Linux x86_64、Python 3.12.14 的临时目录运行。本人仅参与本次评审。核对了用户入口、对象读取与布局、强弱选择、两个文件的归档发布和验证器的独立重算路径。

## 用户入口与既有结果

按 README 将三个 example 对象以基址 0x101 链接。输出 ZIP 与仓内 demo.zip 逐字节相同，镜像长度为 34 字节，SHA-256 为 `741dfbcae79e6932490ac81562d9ed31fbea4f93d41b7cc9f2d4a2d898d93eae`。在新进程读取该归档并查询 0x106 得到 01。运行 `python -B -m unittest -v`，10 项通过。运行 `python -B oracle.py`，64 例共 384 次节布局、1,152 次重定位均吻合。另运行 `python -B reviews/p05-check.py`，GNU ld 与项目输出均为九字节 `0b 01 00 00 04 00 00 00 a5`。[链接入口](../linker.py) · [反查入口](../inspect_bundle.py)

## 路径环原问题复验

在临时目录内建符号链接 `loop → loop`。先将一个有效对象链接到 loop，再将 loop 当输入并指定已有的好 ZIP 为输出。两次均退出 2，stderr 显示错误路径和 `Too many levels of symbolic links`。原符号链接仍指向自身，好 ZIP 的 SHA-256 保持不变。P05 记录的路径解析错误已修正。[最初审查](p05.md)

## 独立逐地址手算

新样例含两个对象，均只含一段 .row。alpha 段对齐 4、原字节 cc dd 7a，弱符号 mark 位于偏移 2。其偏移 0 放置 ABS16 到 mark，加数 256。beta 段对齐 8、原字节 ee 5a，强符号 mark 位于偏移 1。其偏移 0 放置 PC8 到 mark，加数 −2。按 alpha、beta 顺序以基址 0x31 链接，两段起始地址为 0x34、0x38。胜出符号位于 0x39，两个修补值分别为 313 和 −1。

| 地址 | 反查结果 | 原字节 → 落盘字节 |
|---|---|---|
| 0x31–0x33 | alpha 对齐到 0x34 的前置填充 | 各 00 |
| 0x34、0x35 | alpha 的 ABS16，字段字节序号 0、1 | cc dd → 39 01 |
| 0x36 | alpha 源字节，段偏移 2 | 7a → 7a |
| 0x37 | beta 对齐到 0x38 的前置填充 | 00 |
| 0x38 | beta 的 PC8 | ee → ff |
| 0x39 | beta 源字节，段偏移 1 | 5a → 5a |

从输出 ZIP 提取 image.bin，恰为 `00 00 00 39 01 7a 00 ff 5a`，SHA-256 为 `19abaa4fe07855df50019edb514ed11d834230af0f91e1dae60e40de1e96d649`。逐地址分别启动九次 inspect_bundle.py，九行均符合预期。三次命中重定位字段时，候选列表均标记 alpha 的弱定义被覆盖、beta 的强定义胜出。把落盘地址 0x35 的字节改成 02 并同步修改 map 的镜像摘要，查询另一个地址 0x36 仍退出 2，诊断为 `image mismatch at 0x35: expected 01, got 02`。

本结论覆盖自定义 JSON 对象、32 位地址、小端显式加数和本机 ZIP 工作流。格式或目标 ABI 的扩展另需相应的布局与工具链对照。
