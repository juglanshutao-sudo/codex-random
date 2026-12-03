# P15 展望符合并镜 · 独立终审

**结论：通过。** 初审发现的 Python 优化模式转移丢失问题已关闭。V3 的自动 token 前缀与手工重放确实抵达相应规范表项；在实际 Bison 表上也能将同一展望符留在输入中，看到相同的候选规约。

署名：本批独立系统评审代理 systems_review。冻结提交 2ab76a99f55c2d6568f8d1decfec4bde7dd6ddba，实测副本 85 个跟踪文件与该提交 Git blob 标识均相符。审读 mirror.py 中的最短派生、来源路径和 ACTION 重放，以及两个回归入口和 Bison 对照器。运行环境为 Linux x86-64、Python 3.12.14、GNU Bison 3.8.2、m4、GCC 14.2。

- **原问题回放。** 普通和 -O 入口均接受原可空样本，轨迹均为 2、3、6、5、1。新生成的 Bison XML 作为参照，两种解释器模式下，原先四份文法共 116 个状态、173 条带目标转移均吻合。[初审](P15.md) · [原探针的终审输出](P15-final-regression.log)
- **公开验收。** 在副本普通和 -OO 模式分别运行 unittest 发现的全部 15 项用例，全部通过。重新调用 tests/oracle.py 构建五份 Bison 文法、十张表和 C 解析器，覆盖 156 个归一化状态和 6746 个长度至 4 的 token 流。[验收日志](P15-final-baseline.log)
- **新功能独立验证。** 另写可重复前缀文法，符号路径 L、atom 抵达 EOF 上可同时规约第 6、7 条规则的位置。工具自动给出 op cl atom，规范和合并表均显示同一规范来源，普通与 -OO 的整个 JSON 报告一致。以新生成的 Bison 规范表为独立执行器，短前缀的 5 次动作、手工输入三组 op cl 后再接 atom 的 13 次动作和末尾的两条候选逐一吻合。将 token 预算减到 2 会报告 token_budget；手动输入 atom 返回 no_action 和退出码 1。[独立文法、Bison 重放检验器](P15-final-check.py) · [原始轨迹](P15-final-independent.log)

以上检验说明这些前缀确实到达给定表项。自动搜索限于一条最短符号路径及一种有限派生，这一限制已写入产品说明。

## 从最终交付检出重放

按项目 README 安装 GNU Bison 3.8.2、GNU m4 与 C99 编译器。将 bison、m4、cc 加入 PATH，保留 Bison 安装附带的数据目录。自定义工具安装可设置 BISON_PKGDATADIR、M4、CC。 在含有终审脚本的最终交付仓库运行以下命令。[重放器](replay-final.sh) 从当前检出取评审脚本，用 `git archive` 仅导出上述冻结提交的项目子树到新临时目录，再运行公开验收、初审反例和新增终审检验。源码与评审脚本分别取自对应版本。

```sh
sh _lab/batches/20261202-ad336fbe1d/reviews/systems_review/replay-final.sh P15
```
