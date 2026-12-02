# P13 Unspool VM · V2/V3 独立关闭复验

审查人 `/root/systems_review`，未参与本次实现。单独导出冻结提交 `2ce0309049e4d7a5d1b131e93d36c7a95de855a1`，在 Linux、Python 3.12.14 上复验。V1 的 S13-1 与 S13-2 均通过。

独立程序连续读取 0、−7，两次写入同一单元，先后发出 −7 与 0，再在其他代码之前 HALT。分别在 run、state、撤销一步及重放时观察；停止时均没有 next，撤销后 next 恢复为 HALT。按 emit、emit、store value、read、store value、read 查找，依次落在历史第 8、6、4、3、2、1 步执行之前。撤销覆盖恢复旧值 0，撤销首次写入删除单元。重放全部 9 步，PC、停机位、输入位置、栈、内存与输出逐项等于原终态，日志仍为 9 项。

停在第 3 步后，往前找只在未来出现的 emit、拼写大小写不符的单元，以及三种错误语法均返回 2。分别和前一条事件比较，机器状态、position、recorded、next 均完全保留。项目套件 7/7 通过，README 的 watch.session 六行输出与交付 trace 逐字节相同。逆向搜索采用线性扫描，仍受会话历史规模影响。

复验命令为 `python -B /tmp/33f-reviews/systems/final_probe13.py`、`python -B -m unittest -v` 及 `python -B unspool.py examples/register.us --input 20 --input -7 --script examples/watch.session`。
