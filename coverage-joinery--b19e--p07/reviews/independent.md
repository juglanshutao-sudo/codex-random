# P07 · V1 独立复核

评审 /root/p13 未参与 P07 源码与夹具实现。通过 git archive 单独解包 09b4e0439fe46cbcd417a6e2ad0c7a2250e05ccc，在临时目录独立运行。环境为 Linux x86-64、Python 3.12、GCC/gcov 14.2.0 与 gcovr 8.6。

## 实测

- 运行 10 项 unittest，全部通过。执行 `python tools/capture.py fresh-capture`，以两个独立插桩构建生成 negative 和 range trace，以另一构建累计运行两组输入。重新合并后与仓库样例结果逐字节一致。执行 `python tools/verify_capture.py fresh-capture --merged fresh-rejoined/merged.info`，逐点核对 10 行、6 条边、2 个函数。原始 gcov 中两个明确的零经过导出器被写成横线，复核脚本正确单列。
- 使用 README 的 merge、explain 以及再次 merge；两次 merged.info 字节相同。行 8 的 2 次执行分别来自负分片的 0 和范围分片的 2，两条分支分别见证横线加 1。混入 mismatch 后退出 1，只有 audit.json，其中具体定位到两份输入第 3 和 21 行的校验冲突。
- 阅读解析、函数方言选择、分支未知值合并、发布与 explain 的源码和 NOTES。核查 geninfo 手册中的 FNL/FNA 记录，缓存的 gcovr LCOV 文档与实际 gcc/gcov/gcovr 采集证据。跨版本的真实样例能支持分片核对与归因。

## 待修问题

1. **P07-R1 · 合法的现代函数记录导出后不能重开。** 建立一个含 `SF:x.c`、`FNL:1,5`、`FNA:1,2,12,worker`、`end_of_record` 的 tracefile。第一次 merge 成功，却将组降级为 `FN:5,12,worker` 和 `FNDA:2,12,worker`。再次 merge 把 12 解释为结束行，退出 1，报 unpaired FN/FNDA。FNA 的第三字段是完整别名，解析器本身接受带逗号的名称。负责人 P07 应保留可无歧义重开的函数编码；复验需往返核对名称、范围和计数。
2. **P07-R2 · 损坏的审计文件触发内部异常。** 在独立目录放置内容为 `{}` 的 audit.json，运行 `python joinery.py explain 目录 x.c 1`。命令回溯至 `audit["status"]`，退出 1。README 约定读取审计失败返回 2。建议在公开入口校验审计格式，将缺字段或来源引用失效作为输入错误报告，避免输出未经核对的部分归因。

V1 真实工具样例通过；以上两项影响可重读及出错诊断，判定需要修订。报告未修改实现。
