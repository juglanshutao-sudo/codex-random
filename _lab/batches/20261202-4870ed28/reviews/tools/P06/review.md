# P06 测试余迹 · V1 独立审查

审查人 `/root/review_tools`。被审提交 `9b16c4f6cbf86d12fb0efddf2a4ed4187a4452aa`，项目 `context-remnant--4870ed28--p06`。结论为语句和物理行已对齐的输入通过；普通模块文档字符串会使真实有效报告整份无法使用。

## 需求和实现

coverage.py 提供每行执行上下文，pytest-cov 可为具体用例采集上下文，Testmon 从执行依赖挑选可能受代码更动影响的测试。维护者反向问“删掉这些测试后哪一行失去最后见证”，需要将所选标签与每行的全部标签作差。实现逐文件合并分片、记录报告出处，使用摘要和语句集合检查部分来源冲突；完全相同源码仍需调用者自行核实。三项参照支撑这个维护场景，本轮没有用户访谈。[coverage.py](https://coverage.readthedocs.io/en/7.12.0/contexts.html) · [pytest-cov](https://pytest-cov.readthedocs.io/en/latest/contexts.html) · [Testmon](https://www.testmon.org/blog/determining-affected-tests/)

## 运行与问题

用 coverage.py 7.12.0 分别实际执行全体及仅保留本地送货的路径。独立六行样例第一行为注释时，预演和删后实跑均只有第 6 行失去覆盖。标签拼错与残缺 JSON 各返回 2。作者的 `verify.py --fresh` 四轮重采集为 10、9、11、9 个已覆盖语句，4 项测试通过。[独立命令、逐行原生记录与结果](v1-raw.txt) · [原套件重采集](v1-suite.txt)

换成第一行模块文档字符串，完全相同的两种测试运行仍从 4/4 变成 3/4，新增缺行仍只有第 6 行。全测 JSON 的 `executed_lines` 多含第 1 行，`summary.covered_lines` 却为 4。V1 对整份输入返回 2。README 已注明此限制，拒绝的行为能防止把文档字符串算成语句；实际代价是许多带文档字符串的项目无法得到任何结论。建议添加能与报告核对的同版本源码映射，复验应同时覆盖文档字符串、多行表达式和源码不匹配。基于历史轨迹的预测仍须用真正移除后的测试运行验证。

安装 coverage.py 7.12.0 后在本目录执行 `python -B replay.py /path/to/context-remnant--4870ed28--p06`。[探针](replay.py)
