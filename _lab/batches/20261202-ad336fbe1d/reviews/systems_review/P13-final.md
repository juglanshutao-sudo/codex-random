# P13 行号间隙 · 独立终审

**结论：通过。** 初审报告中的已回收函数误报已关闭。保留原始 DWARF 行的同时，query 对可执行文件字节求交；audit 输出被排除的区域、原因、程序头及同时覆盖的行来源。

署名：本批独立系统评审代理 systems_review。冻结提交 3d407e701ae2f498acafad9039b693a1f42923bc，实测副本的 72 个受跟踪文件与该提交 Git blob 标识全部相符。审读 line_interval.py、src/dwarfline.py、tests/verify_loads.py 及链接脚本。环境为 Linux x86-64、Python 3.12.14、GCC 14.2、Clang/LLVM 19.1.7 和 GNU binutils 2.44。

- **原问题回放。** GCC 和 Clang 节回收文件的地址 0、1、5、0xb 均为 unmapped，与 GNU addr2line 相符，used 入口仍正确。可执行 LOAD 确实从 0 起的独立对照仍把地址 0 映射到第 11 行，4 与 0xb 无映射。[初审](P13.md) · [同一脚本的终审原始输出](P13-final-regression.log)
- **公开入口。** 在干净副本运行 `make test verify demo demo-audit`。8 项单元测试、6 个 ELF 的 308 个装载检查探针以及原 LLVM/GNU 双编译器流程均通过。只读缺口、补零区、两段重叠和区间排他终点的检查均通过。[完整输出](P13-final-baseline.log)
- **新增独立反例。** 在同一 ELF 内同时构造零地址的存活函数和映射到零的已丢弃函数。以 GCC、Clang 分别编译，GNU ld 节回收，nm 仅剩 kept。对两份文件各检查 18 个逐字节查询，用 readelf 的 PF_X 范围与 LLVM 的原始行计算候选。地址 0 均为 ambiguous；GCC 有 3 段、Clang 有 4 段来源重叠，audit 的来源和每字节查询逐一吻合。此例确认了文档所述局限：行表和程序头无法单独确定重合处是哪一个函数留下了失效记录。[源码与检验器](P13-final-check.py) · [读表工具、查询和逐地址断言结果](P13-final-independent.log)

## 从最终交付检出重放

按项目 README 安装 GCC、Clang、GNU binutils、GNU Make 和 LLVM 19。确认 gcc、clang、as、ld、objcopy、llvm-dwarfdump 和 addr2line 位于 PATH。 在含有终审脚本的最终交付仓库运行以下命令。[重放器](replay-final.sh) 从当前检出取评审脚本，用 `git archive` 仅导出上述冻结提交的项目子树到新临时目录，再运行公开验收、初审反例和新增终审检验。源码与评审脚本分别取自对应版本。

```sh
sh _lab/batches/20261202-ad336fbe1d/reviews/systems_review/replay-final.sh P13
```
