# P13 独立评审 · 本机终端能力、轨迹和导出

评审者 /root/literature，2026-12-02，批次 20261202-2c70a828，冻结提交 `9526de2f1154213e5d1786de9b79e4766c3d3fd0`。从私有对象库逐 blob 提取项目，在 Linux x86_64 6.18.64、CPython 3.12.14、ncurses 6.5.20250216 上实测。工作目录 `/tmp/umber-p13-literature-v1/terminal-loom--2c70a828--p13`。本评审没有参加研发，未使用 Dot。

**V1 判定**　实机能力分支、单步、偏移轨迹、成功导出和求值出错时保留旧文件均可复验。双文件发布失败时会覆盖已有输出，须处理并独立复验后再签发最终结论。

## 实机基准与重新打开导出文件

每组分别执行 `python -B run.py --term TERM --cap CAP --out result.bin --trace steps.jsonl ARGS` 及 `tput -T TERM CAP ARGS`。脚本独立重新读取 raw 和 JSONL，将所有 emitted 按字节拼接，得到与 raw 完全一致的结果；每对相邻事件都满足上一条 next 等于下一条 offset。

|本机终端 / 能力|参数|项目 raw 十六进制|tput 十六进制|事件数|
|---|---|---|---|---:|
|linux / cup|37,41|1b5b33383b343248|1b5b33383b343248|8|
|screen-256color / setaf|196|1b5b33383b353b3139366d|1b5b33383b353b3139366d|15|
|xterm-256color / setaf|7|1b5b33376d|1b5b33376d|12|
|xterm-256color / setaf|8|1b5b39306d|1b5b39306d|18|
|xterm-256color / setaf|15|1b5b39376d|1b5b39376d|18|
|xterm-256color / setaf|16|1b5b33383b353b31366d|1b5b33383b353b31366d|15|
|vt100 / cup|2,9|1b5b333b313048243c353e|1b5b333b313048|8|

vt100 的 `$<5>` 由 tputs 处理，在 tput 最终输出消失。独立调用系统 `curses.tparm(curses.tigetstr('cup'),2,9)`（预先 `setupterm('vt100',1)`）返回 `1b5b333b313048243c353e`。项目与所承诺的参数展开层吻合。README 开头称产物为「终端收到的原始字节」在这个实机设备描述上有歧义，宜称为「能力串参数展开后的字节」，并在首次提及处提示延迟指令可能被输出层处理。此次测试没有向硬件投递字符。

## 单步与失败路径

执行 `python -B run.py --step --file examples/label.ti --out step.bin --trace step.jsonl s:fish 63`，给 stdin 输入 n 和 c。退出码 0，重新打开得到 `b'short:[fish        ] 003f\n'`，20 条完整 JSON 事件。随后沿用这两个现存文件实验以下输入。

|输入|实际结果|两个旧文件|
|---|---|---|
|单步 `%{2}%d`，输入 q|退出 2，stepping cancelled|均逐字节保留|
|`axis%p2%+`|退出 2，byte 7: stack underflow at %+|均逐字节保留|
|`%?%p1%tX`|退出 2，byte 0: unterminated %? conditional|均逐字节保留|

另用不可用 TERM 与 dumb 缺少的 setaf，均退出 2，并标出了未找到的终端或能力。运行 `python -B verify.py`，返回 30 个本机 tput 对照、49 个整数格式差分、8 个带偏移的错误案例和四条嵌套路径。独立输入和原始输出位于 `/tmp/umber-p13-literature-v1/check.py`、`check.txt`、各能力的 .bin / .jsonl 及 `stock.json`。

## 已有原始输出被部分覆盖

`run.py:118` 先替换 raw，再在第 120 行替换 trace。用现有目录作为 trace 的目标，能力合法、解析和求值均成功，程序最终报告失败，但原始文件被替换。测试只使用专属临时目录。

```sh
p=/tmp/umber-p13-literature-v1
mkdir -p "$p/dir-not-file"
printf KEEP > "$p/rollback.bin"
python -B run.py --source HELLO --out "$p/rollback.bin" --trace "$p/dir-not-file"
od -An -tx1 "$p/rollback.bin"
```

退出码 2，stderr 含 `[Errno 21] Is a directory`；文件内容是 `48 45 4c 4c 4f`（HELLO）。用户重试时可能把已经覆盖的文件当成上次成功导出的原件。建议发布前校验两个目标，发布途中失败时恢复已有成对产物，或确保可恢复并给出明确状态。验收需复查两个成功路径、目录目标和第二次替换出错时旧内容能否保留。
