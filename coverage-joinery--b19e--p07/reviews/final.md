# P07 · 独立终验

评审 /root/p13。对提交 `822f6dad7b83f1df5464a1114e36ed56beb703ce` 单独 git archive 解包，用 Linux、Python 3.12、GCC/gcov 14.2.0 和 gcovr 8.6 独立运行。未参与 P07 实现与修正。

- P07-R1。以五行为函数起点、无结束行的 FNL 和 `FNA:1,2,12,worker` 构造源记录。两次 merge 的 merged.info 完全同字节。重开 audit.json，函数的起点 5、结束位置 null、完整名称 12,worker 和计数 2 均正确。
- P07-R2。分别给 explain 提交 `{}`、只含 status 的 JSON，以及将合法审计的记录来源改为不存在的 input 999。三次均退出 2，标准输出为空，分别报告缺失格式或缺失输入，均无 Python 回溯。
- 使用 `python -B -m unittest discover -s tests -q`，13 项通过。把原始 negative、range 两分片合并，得到 10/10 行、6/6 分支、2/2 函数；再次导入输出后逐字节一致。
- 执行 `PYTHONPATH=/tmp/b19e-p07-gcovr python tools/capture.py three --with-repeat`。用三个新采集的独立分片运行 merge、impact --json、tools/verify_impact.py 与 tools/verify_capture.py，后者对累计编译器运行的 10 行、6 边、2 函数逐点核对成功。按另两分片的实测命中取并集，省去 negative 会丢第 6 行及第 5 行的边 0，省去 range 会丢第 11 行及第 8 行的边 1，省去 repeat 没有任何独占命中，三组均未丢函数。

两个原问题关闭；真实工具的覆盖计数、重新导入及独占贡献证据均通过。
