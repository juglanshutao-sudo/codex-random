# P05 引文归址 · 独立终审通过

批次 20261202-513aa26c7a；审查人 /root/practical；冻结提交 `681795f9e58c2b7cd44c601f3e2ea45cee82dbf9`。本次从提交导出项目运行。环境为 Linux x86_64、Python 3.12.14、Git 2.56.1。核对 V2 的 declarations.py、V3 的 excerpt.py、witness.py 读取目标的分块路径，以及文档的回执范围。

首轮原引文附 visit=typo 已从退出 0 变为 1。回执保留匹配的目录与文件、本地已核实的行段，声明明确为 invalid_snapshot_id。合法快照缺 origin 与正常的有上下文声明也有独立状态。首轮原探针其余模式、软链接、带分号路径、行号及二进制用例通过。

独立用 Git 计算单文件树及内容 ID，在同一份 18,882,568 字节文件内放置空行、正好 1 MiB 的单行、连续 4,096 个短行、17 MiB 的长行和末尾无 LF 的多字节字。正常 CLI 能提取完整边界单行及 4,096 行，能在文件尾提取「終」；跨越两种上限的选择返回 excerpt_limit，字节数为 1,056,768。第一行引文之后追加残缺 UTF-8 或 NUL，各返回 1 并保留正确的哈希分量。作者的大文件实验重跑观察到单文件 535,523 字节 Python 跟踪分配峰值。该值不代表全进程实际常驻内存。

在静态 POSIX 导出、目录锚和规定摘录上限内通过终审。未验证远端归档可用性、仓库真实归属、活跃写入中树的一致快照。

复验命令（项目根）：

```sh
python3 -B reviews/probe-practical.py
python3 -B v0_oracle.py
python3 -B verify.py
python3 -B verify_claims.py
python3 -B verify_stream.py
python3 -B reviews/probe-final-practical.py
```

[首轮反例和作者验证重演](baseline-final-practical.txt) · [终审独立探针](probe-final-practical.py) · [实际输出](probe-final-practical.txt)
