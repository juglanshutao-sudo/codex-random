# 立项与证据

批次 20261201-b19e74a3 · P07 · 类别 C · 负责人 /root/p07 · 登记提交 15bf115。实现和证据位于本目录。目标是让分片覆盖计数可合并、可追查，且让使用者能据冲突报告修正输入。验收包括真实编译器样例、与累计运行的逐点对照、不同 LCOV 方言、失败产物和重开。

## 需求与参照

资料于 2026-12-01 读取。以下参照为接口和行为资料，项目不分发这些工具或文档。

1. Linux Test Project 的 lcov(1) 描述实际合并动作：多份 tracefile 按测试名和文件名相加。我们的汇总用途跨 TN，故把原 TN 放进审计，并给输出一个汇总名。geninfo(1) 确定 VER、行校验值、BRDA 的短横线和 2.2 函数别名组语义。其分支合并还包含启发式对齐，我们选择拒绝无法充分对齐的结构使 CI 可复查。[lcov 合并操作](https://manpages.debian.org/testing/lcov/lcov.1.en.html#-add-tracefile) · [geninfo 格式](https://manpages.debian.org/testing/lcov/geninfo.1.en.html#TRACEFILE_FORMAT)
2. gcovr 的实际 LCOV 导出支持版本切换、测试名以及源码校验。采集两个真实分片，版本 1.x 和 2.0 有无 VER 的差异进入样例。gcovr 8.6 的导出器把未取到的分支数 0 写成短横线，此处仅能保留收到的观察。[gcovr 输出文档](https://gcovr.com/en/stable/output/lcov.html)
3. GCC 的 gcov -bc 提供有别于 LCOV 格式的逐行记录、分支是否被求值以及整数取分支次数。用独立构建中重复执行两次的输出作为核对基准。[GCC Invoking Gcov](https://gcc.gnu.org/onlinedocs/gcc/Invoking-Gcov.html)

工具为 Python 标准库、GCC/gcov、gcovr，以及作为独立读取器的 Debian lcov 1.16。项目为原创 CLI，无界面和第三方资产，MIT 许可覆盖本目录原创代码、C 样例、文档及其生成的测试材料。GCC/gcov 工具使用 GPL，手册使用 GFDL；lcov 使用 GPL-2.0-or-later，gcovr 使用 BSD-3-Clause。第三方工具均独立安装。无服务调用和运行时网络依赖。

## 迭代记录

| 阶段 | 目标和实质变化 | 运行证据 | 当时遗留 |
| --- | --- | --- | --- |
| V0 核心 | 验证同一 C 源的两个独立编译分片能由累计编译器运行核对。用 GCC --coverage、gcov -bc 和 gcovr 两种格式采集，检查实际数字并记录负例。 | [原始命令及版本](evidence/capture/commands.txt)，[独立逐点结果](evidence/v0-counts.txt)。10 行、6 边、2 函数相符；两个分片各有一处明确 0 被导出为短横线。 | 需要在导入/合并时审计短横线和缺失版本，安全处理中止。 |
| V1 完整工作流 | 增加 LCOV 解析器、两代函数记录、显式路径映射、身份/布局冲突、事务式发布、逐点审计和 explain。成品可重开。 | [10 项测试](evidence/tests-v1.txt)，[实测完整合并](evidence/v1/)，[冲突拒绝](evidence/rejected.txt)，[外部 LCOV 读取](evidence/lcov-summary.txt)。累计 GCC 运行和导出逐点相符。 | 等待独立评审。未对大规模输入测量，尚未与真实 2.2 多别名导出器交叉验证；该语法有专门人工夹具。 |
| V2 修正 | 独立评审复现两个缺陷后，修正无结束行的数字逗号别名的编码选择；读取 format 1 审计时先核验来源路径、记录、观测、总计及函数定义，再生成解释。 | [V1 红灯回归](evidence/v2-before.txt) · [V2 的 12 项测试](evidence/tests-v2.txt) · [原始独立评审](reviews/independent.md)。重开 12,worker 的范围、名称、计数及文件字节一致；损坏审计返回 2，标准输出为空。 | 逐点 explain 可追溯单行，分片被移除的整体影响仍需汇总。 |
| V3 深化 | 新增 impact，在文件粒度计算每个分片的命中与唯一命中位置，覆盖多 TN、多个函数别名及未知分支。实际编译、运行并导出第三个部分重复分片；另一个构建连续执行三次以检验总数。 | [13 项测试](evidence/tests-v3.txt) · [重建命令和原始 GCC 输出](evidence/impact-capture/) · [独立逐点移除实验](evidence/impact-oracle.txt) · [独立累计对照](evidence/impact-cumulative.txt) · [LCOV 1.16 重开](evidence/impact-lcov.txt)。去掉 negative 或 range 各丢 1 行、1 边，去掉 repeat 不丢任何命中。 | 正计数的唯一归属取决于提供的分片集合；人工构建与编译器别名夹具的范围如 V1 所述。 |

V3 的独立核对程序只读取 gcov 文本及已保存的 impact JSON。把每个分片自身的命中集合与其余分片的并集作差，逐项比较源代码行、行内分支序号及函数名。该 C 夹具每个条件行只有一个条件块。通用 CLI 仍按完整块和分支身份区分点。未参与 P07 实现的评审者负责修正后的最终复核。
