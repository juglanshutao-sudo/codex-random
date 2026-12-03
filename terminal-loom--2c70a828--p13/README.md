# 终端字节织机

给终端应用、调试工具开发者使用的 terminfo 参数语言解释器。假如只有调色板第 16 号表现异常，可以装入本机的 `setaf`，依次输入 7、8、15、16，观察哪一次比较把执行切到扩展色分支。可保存参数展开后的原始字节、其十六进制表示和逐条执行轨迹。例如 vt100 的 cup 展开后含有延迟标记 $<5>，设备输出层 tputs 会进一步处理它。

## 从一个真实颜色开始

需要 Python 3.9+。示例文件模式仅依赖标准库，本机数据库模式另需 Unix Python curses 和对应 terminfo 数据库。复验需要 ncurses 的 tput 及 xterm-256color 描述。命令在本目录运行。

```sh
python -B run.py --cap setaf --term xterm-256color --trace /tmp/color-steps.jsonl --out /tmp/color.bin 16
tput -T xterm-256color setaf 16 | od -An -tx1
python -B run.py --cap cup 23 79
python -B run.py --step --file examples/label.ti s:doorway 127
python -B run.py --source '\E[%i%p1%d;%p2%dH' 0 0
python -B verify.py
```

第一条输出 `1b5b33383b353b31366d`，即 ESC 后接 `[38;5;16m`。交互单步在每条指令执行后显示状态，回车或 n 继续一步，c 执行至末尾，q 撤销本次导出。文件模式原样读取二进制，包括末尾换行。示例把名字按字节长度分类并对齐，再将编号按四位十六进制排印。用 `s:fish` 和 `s:courtyard` 可换到另外两条分支。

`--source` 接受 UTF-8 文本和 `\E \e \n \r \t \b \f \s \\ \, \xHH`。用 `--file` 装入其他原始字节。十进制整数可带 `i:` 前缀，字符串用 `s:`，任意字节用 `hex:`。最多九个参数，缺失参数初值为零。stdout 只打印结果的十六进制，`--out` 写原始字节，`--trace` 写 JSON Lines。解析或求值失败退出 2；既有输出在这两类失败或用户取消时保持完好。发布前检查两个目标，用同目录硬链接暂存旧文件，第二次替换失败时恢复第一次替换。POSIX 端按固定顺序锁定目标目录，串行执行本工具的发布操作。此回滚针对进程内报告的文件系统错误；跨文件的瞬时读取和异常断电没有事务快照保证。硬链接不可用时在覆盖前报错。

## 解释轨迹

每行的 offset 是解码后的程序字节下标。source 是本条指令的原始字节，before / after 是执行前后的栈，栈顶在右，字节串以带 bytes 字段的十六进制对象表示。emitted 是当前指令新增的输出，next 是下一条实际执行的字节下标。看两条 %t 的 next 可定位第 16 号颜色在哪一步走入长编码。[实机分支轨迹](evidence/color16.jsonl) · [带字符串的三分支示例](examples/label.ti) · [示例生成的字节](examples/label.out)

## 语义与边界

编译器保留源偏移并回填条件跳转，同时支持嵌套条件和 ncurses 真实使用的省略第二个 %? 的 else-if。运行机支持 %p1..9、%i、%{n}、%'c'、%l、%P / %g、双目算术与比较逻辑、单目 ! 和 ~、%%、%? / %t / %e / %;，以及有界的 d/o/x/X/s/c 格式。字段宽度/精度至 4096，程序至 64 KiB，输出至 1 MiB。整数使用有符号 32 位，除法向零截断，余数与被除数同号。%i 每次展开只递增一次。运行时严格检查栈深和类型，报错给出指令起点，错误与 ncurses 的宽容行为可能不同。

同一 Python 进程可用 `expand(program, params, context=variables)` 跨成功调用保存大写变量，小写变量每次归零。%c 只接受 0..255，按本机 ncurses 的 NUL 约定将 0 映射至 0x80。字符串用字节长度和精度，可包含 NUL；C API 的 NUL 终止字符串有不同边界。项目只覆盖 terminfo 参数展开层。二进制数据库由系统加载；tputs 填充延迟保留原始文本；历史 termcap 隐式栈方言、Unicode 字符宽度、终端绘制及硬件传输均在范围之外。最大未知是历史实现间对不合类型/未定义程序的不同处理，所以实机基线选用有效能力串，另以本项目明确的错误语义验证坏输入。

## 技术参照与来源

2026-12-02 对照以下能力。三份资料均用于理解语义，自编 Python 实现和示例；运行时从本机数据库载入，证据中仅保留被测能力与输出。

* 阅读 ncurses terminfo(5) 的参数语言、变量生存期和链式条件，本机运行 infocmp 和 tput 捕获数据库串和字节结果。以此检查三条分支、屏幕角点和格式，未覆盖完整的终端库功能。[ncurses terminfo(5)](https://invisible-island.net/ncurses/man/terminfo.5.html)
* 阅读 Rust terminfo 0.9.0 的 Expand 接口、Parameter 类型和可传递的 Context 源码。借鉴其区分字节值、整数与跨次变量的接口；本作增加可定位的分支轨迹。未编译运行该库。[Rust expand.rs](https://docs.rs/terminfo/latest/src/terminfo/expand.rs.html)
* 阅读 TCell v2 的 TParm 和 TPuts 接口。前者运行 cup/setaf 参数程序，后者负责设备延时；此处专注前者。未运行 Go 项目。[TCell terminfo](https://pkg.go.dev/github.com/gdamore/tcell/v2/terminfo#Terminfo.TParm)

Python 采用 PSF License；系统 ncurses 采用其开源宽松许可证；没有打包第三方库和整个 terminfo 数据库。近邻 stack-contours 研究求值顺序，reverse-leaf 恢复执行状态，本作使用可以直接与系统终端工具逐字节对照的领域程序。负责人 /root/p13，项目为批次 20261202-2c70a828 的 P13。阶段实测与剩余问题见 [研发记录](STAGES.md)。

## 找出哪条分支改变了输出

先比较两个真实颜色模式，再反查输出字节。现成轨迹足以离线运行这两条命令。

```sh
python -B inspect_trace.py examples/color7.jsonl --compare evidence/color16.jsonl
python -B inspect_trace.py evidence/color16.jsonl --byte 3
```

颜色 7 和 16 的第一次路径分歧发生在程序偏移 13 的 %t，分别走向 15 和 23。第一个不相同的**输出**在下标 3。颜色 7 的这个字节源于偏移 19 的数字输出，颜色 16 的同一位置来自另一条指令。单个查询给出产生该字节的指令、进出栈、该指令占据的输出范围与此前走过的分支。查询器检查事件间的偏移连续性，给出损坏行号；独立 JSONL 没有原程序和终点签名，无法认证来源或证明未截去完整的末尾事件。[差异报告](evidence/v3/color-fork.json) · [反查示例](evidence/v3/output-byte3.json)

`python -B verify_terminals.py` 在各自独立进程中装入 vt100、linux、screen-256color 和 xterm-256color，分别捕获系统 tparm 与 tput 的字节。vt100 / cup(2,9) 的参数结果有 11 字节，含 $<5>；本机 tput 输出 7 字节。程序没有向终端硬件发包。验证覆盖 6 个样例中全部 50 个输出位置。[实机记录](evidence/v3/terminals.json)

[独立审查、修正与 V3 复验](reviews/README.md)
