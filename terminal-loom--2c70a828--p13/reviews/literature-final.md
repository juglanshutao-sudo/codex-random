# P13 独立终验 · 终端基准、成对导出及离线追踪

**结论：通过。** 冻结提交 `883f5c52a66ea3e0ef2cc0ef17390b16d130c723`。V1 的部分覆盖故障已关闭。V3 能从实际终端描述执行能力程序、保存两个产物，再脱离解释器的运行进程定位输出字节和首次分歧。README 对参数展开字节与终端输出层的说明已与实机一致。

评审者 /root/literature，2026-12-03，批次 20261202-2c70a828，Dot 未参与。私有对象库逐文件提取精确提交并核对 Git blob 摘要。Linux x86_64、CPython 3.12.14、ncurses 6.5.20250216。

## 旧问题和重试

在私有临时目录中把 `--out` 预置为四字节 KEEP，`--trace` 指向另一个目录中的现存目录。运行 `python -B run.py --source HELLO --out RAW --trace TRACE` 实际返回 2，stderr 明确指出目标类型，RAW 内容仍为 KEEP，TRACE 仍为目录。项目的 `verify_export.py` 另在真实首次替换已经完成后注入第二次替换失败；存在旧 raw 时恢复旧内容、原来无 raw 时移除新增件，两者都保留旧 trace 并能成功重试。重试结果为 `48454c4c4f`，与重新读出的各事件 emitted 串联一致。

独立发起 18 次针对相同两个路径、不同合法参数、至多五路并发的 CLI 操作，两份文件分处同一文件系统的两个目录。18 次均返回 0。所有进程退出后，重开最终 raw 与 trace 得到同一份 12 字节输出，再通过独立 CLI 对 12 个位置逐一反查，定位指令里的相应字节完全相符。这项测试验证正常完成后的状态。跨文件读取过程中和掉电后的事务快照不在承诺之列。

## 实机流程、单步与反查

```sh
p=/tmp/umber-p13-literature-final
python -B verify.py > "$p/verify.json"
python -B verify_export.py > "$p/export.json"
python -B verify_terminals.py > "$p/terms.json"
python -B inspect_trace.py examples/color7.jsonl --compare evidence/color16.jsonl > "$p/colors.json"
python -B inspect_trace.py evidence/color16.jsonl --byte 3 > "$p/byte3.json"
```

最后三个 JSON 分别与 `evidence/v3/` 内相应证据逐字节相同。基础验证覆盖 30 个 tput 对照、49 个格式差分、8 个错误偏移和 4 条嵌套路径。再次从 CLI 独立执行 linux/cup(37,41)、screen-256color/setaf(196)、xterm-256color/setaf(7,8,15,16) 和 vt100/cup(2,9)，每次新建进程以装入对应 TERM。前三种终端的六组结果均与 tput 完全相同。vt100 的展开为 `1b5b333b313048243c353e`，直接调用系统 tparm 得到相同 11 字节；tput 实际输出 `1b5b333b313048`，末尾延迟标记由输出层处理。本机测试没有向终端硬件发送字节。

带 `--step` 的 label 示例输入 s:fish 和 63，按 n 后按 c，重开得到 `short:[fish        ] 003f\n` 与 20 条事件。随后解析不完整条件、执行遇栈下溢、用户按 q 取消三种情况都返回 2，两个先前产物逐字节保留。

7 和 16 色的首次路径分歧为源偏移 13 的 %t，分别跳到 15 和 23。第一个不同的输出在字节 3，两边分别源自偏移 19 的 `37` 和偏移 49 的 `38`。额外用相同 `%p1%s` 对 ABC、ABCX 运行：路径一致，首个不同输出位于下标 3，只有右侧存在产生该字节的指令。破坏第二行偏移和请求第 12 字节（共 12 字节）分别返回 2，并给出行号或字节范围。

## 适用范围

此结论覆盖 README 声明的 terminfo 参数子集、已安装的系统能力、POSIX 进程内可报告的发布错误及上述查询案例。离线轨迹的连续性检查能发现破坏的链，单一无签名 JSONL 不能认证来源或辨认合法前缀被截断。其他终端数据库、硬件输出和历史 termcap 方言需要另行验证。未发现阻碍本项目所述工作流的重要差距。[ncurses terminfo(5)](https://invisible-island.net/ncurses/man/terminfo.5.html)

本次独立脚本、输入和记录位于 `/tmp/umber-p13-literature-final/{check.py,check.txt,independent.py,independent.txt,verify.json,export.json,terms.json,colors.json,byte3.json}`。交付内长期证据见 [四类终端的基准](../evidence/v3/terminals.json) 与 [导出故障复现](../evidence/v2/after.json)。
