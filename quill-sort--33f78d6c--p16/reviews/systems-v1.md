# P16 Quill Sort · V1 独立工作流审查

审查人 `/root/systems_review`，未参与实现。以 `git archive 2e0f3776f09b1813c6c319fc9e847a8ca15db5f7` 导出。在 Linux、Python 3.12.14 上审阅初始游程、相邻区间归并、暂存记账和最终文件发布代码。GNU sort 给出稳定和扇入控制的背景，heapq.merge 用各路迭代次序保持同键顺序，SQLite 的 ORDER BY 作为独立排序实现。 [GNU sort](https://www.gnu.org/software/coreutils/manual/html_node/sort-invocation.html) · [heapq.merge](https://docs.python.org/3/library/heapq.html#heapq.merge) · [SQLite 排序计划](https://sqlite.org/eqp.html#temporary_sorting_b_trees)

运行 `python -B -m unittest discover -s tests -v` 共 6 组通过。README 的五条支付事件逐字节还原交付结果。`python -B examples/compare.py --rows 32000` 的两种扇入都和实际 SQLite 3.53.1 的 SHA-256 相同（c602c855…5703584），107 个游程分别用 5 趟、2 趟归并。

另将冻结提交及其祖先的 21 个真实标题独立制成记录，赋予七类顺序键、混用 LF/CRLF，末行去掉 LF。以每游程一行、二路归并验证五层稳定顺序，结果与内存参考排序逐字节相同，2,322 字节输入成为 2,323 字节输出。峰值配额 4,108 字节正好通过，4,107 字节时退出 1，保有旧输出。

**S16-1　受限文件描述符下默认扇入不能完成已有资源可以完成的排序。** 保持同一 21 行输入，在子进程设置 `RLIMIT_NOFILE=16`。不指定扇入时，打开第 12 个输入游程失败并报告 EMFILE；旧目标和临时目录均正常。限制仍为 16，改为 `--fan-in 8` 即成功且字节相符。现有文档说明需要打开每路输入；这一边界属于工作流改进。关闭条件为在请求扇入上限内按实际可用描述符降级，报告实际使用量；若最低二路都无法完成，应说明资源原因并保有旧文件。在降低与解除限制后都核实稳定输出及清理。

复验命令为 `python -B /tmp/33f-reviews/systems/probe16.py`。峰值与累计值度量逻辑数据，不作为物理磁盘吞吐量或进程 RSS 结论。
