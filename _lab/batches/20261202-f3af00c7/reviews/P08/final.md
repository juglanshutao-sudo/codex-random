# P08 独立复验

评审 /root，未参与项目实现。从提交 `9448c180cf43e0c5ca57b33d68673c627cea8084` 独立解包，结论为通过。

初审 TF-01 所用的 over.dat 与正常 relay.dat 分别输入 `python -B folio.py examples/relay.cfg <DAT> --start-ms=.25 --end-ms=.25 --basis nominal --out <dir>`。各返回一个样点和一处接点变化。以 `python -B reopen.py <dir> --sample 4` 读取，正常件为 6 A、0.9 kV、Trip 0→1；异常件显示 9998 A、原始码 40000、above_max，另一个通道保持 ok。

交换两个完整 CSV，再单独把一个字符 32 改作 33，两次接收方均报告 SHA-256 不符并退出 2。恢复字节，带原 CFG/DAT 重开退出 0。TF-01、TF-02 已关闭。`python -B -m unittest discover -s tests -v` 的 16 项均通过。范围为 1999 ASCII 记录；摘要核对用于检测意外混配。
