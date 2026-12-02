# 音系排序证据簿

给每个候选发音填上违反数、标记观测胜者，即可推回一组能解释观测的严格约束排序。遇到互相矛盾的观测，输出指出牵涉的原表行，并给出从冲突核中删去每一项后的实际可行排序。适合音系学课上的排序练习和小型数据分析。

**环境**　Python 3.10 或以上，标准库。进入项目目录后运行以下命令。可从任意目录以脚本绝对路径启动。随附演示在 Linux、Python 3.12.14 上实测。

## 从一次课堂练习开始

```sh
python -B strata.py solve examples/lesson.tsv --save lesson.json
python -B strata.py replay lesson.json
python -B strata.py oracle examples/lesson.tsv
```

第 2 行是 /pat/ 的观测胜者 [pa]，第 3 行是竞争者 [pat]。[pa] 在 NoCoda 上少一次违反，在 Parse 上多一次违反。求解列出第一层 NoCoda 和 Fill，第二层 Parse。同层可任意排序。例如，以 Fill 优先或以 NoCoda 优先，两种严格排序均能解释整张表。换一份数据时，求得的分层只代表一族相容排序。小表可用 `oracle` 枚举总排序，找到第一种相容排序即停止。

把另一组输入 /pa/ 改成课堂上的争议读法 [p]，顺便修订两格违反数：

```sh
python -B strata.py revise examples/lesson.tsv --input /pa/ --winner '[p]' \
  --set '[p]' Parse 0 --set '[pa]' Parse 1 --out disputed.tsv
python -B strata.py solve disputed.tsv --save disputed.json > disputed.txt
python -B strata.py replay disputed.json
```

文本报告中，原表第 2 行胜第 3 行需要 NoCoda 高于 Parse，第 7 行胜第 6 行需要 Parse 高于 NoCoda，第三个约束在这两次比较中均相等。学生可以从报告回到两个确切的候选对。每个删除见证给出的排序只需满足核中余下项。完整数据中可能还有其他冲突核。

现在改变观测胜者，保留刚修改的违反数，重新求解：

```sh
python -B strata.py revise disputed.tsv --input /pa/ --winner '[pa]' --out restored.tsv
python -B strata.py solve restored.tsv --save restored.json
python -B strata.py replay restored.json
```

最后一次重开再次得到第一层 NoCoda、Fill，第二层 Parse。完整终端记录和原始输入、修改表、快照与导出文本都可单独打开。[演示记录](evidence/session/transcript.txt) · [争议表](evidence/session/disputed.tsv) · [冲突解释](evidence/session/disputed.txt) · [修正后快照](evidence/session/restored.json)

## 文件和结果

* 首行固定为 `input`、`candidate`、`winner`，随后为一个或多个唯一约束名。文件采用 UTF-8 和实际制表符，支持 BOM、LF、CRLF 和空行。字段逐格读取；不使用 CSV 的引号转义。空行计入源行号。
* 每个输入恰有一位胜者填 `1`，其他候选填 `0`。同一输入下候选名唯一。同组行可以分散。违反数为非负十进制整数。可用文本编辑器或支持 TSV 的电子表格增加约束、输入和候选；`revise` 适合按名称改观测，另存新表。
* 比较表中 W 表示胜者违反较少，L 表示较多，等号表示相等。每行列出首次决定这对候选胜负的层及其 W 约束。无解报告的 Partial level 是停滞之前的部分证据。
* 冲突核保证删除极小。对核中任一对，移除它后其余核成员都有可行排序。不同遍历顺序可能给出大小不同的核。违反数相同的一对会单独导致严格胜负无解。[同分练习](examples/tie.tsv) · [三约束循环](examples/cycle.tsv)
* JSON 内嵌精确输入文本、其 SHA-256、分层、行号与证据。重放会从头重算并核对存储内容；自洽性校验不能认证数据作者。输入包含隐私数据时需按原 TSV 同等保管快照。
* 退出码 `0` 表示已求得可行排序、成功重开可行表，或已写出修订表。有效无解结论在 solve、replay 和 oracle 中均返回 `1`，适合脚本区分。输入、重放校验或 I/O 错误返回 `2`。生成文件的目标目录须已存在。

## 复验

```sh
python -B check_mechanism.py
python -B -m unittest -v test_tableau
python -B demonstrate.py --out rerun
```

独立判定器按原始数值逐列比较候选，枚举至多七个约束的总排序。V0 对 615 个系统核对可满足性，检查 4,437 个层内细化与 458 个核删除见证。V1 的原生 CLI 演示从输入经争议、修正至重开，共十次操作；另有十一项自动化测试。含 480 个比较、12 个约束、12 项矛盾核的合成课表在五次运行中的中位耗时约 0.02 秒。可用脚本重建大小、种子及每次耗时，该数值随机器和比较结构变化。[机制实验](evidence/v0.json) · [单测](evidence/tests.txt) · [耗时原始记录](evidence/session/performance.json)

## 实现与来源

读入和回放在 `tableau.py`，分层与删除核在 `ranking.py`，独立总排序判定在 `oracle.py`。本项目只分析给定候选集合、严格排序和单胜者。不同候选可以有相同标记，若要求其中一位严格压过另一位则产生同分冲突。该工具适用于构造与检查给定模型，不从语料推断违反数。

算法与示例代码由本批原创，采用 Python、标准库 unittest、终端子进程和独立穷举用于机制及端到端核对。示例是教学用手写数据；/pat/ 的现象方向据 Praat 公开教程，其余候选和计数为本项目构造。无第三方可执行文件、数据表或素材随附。参照、模型论证、阶段范围与剩余工作见下列记录。[设计及三项参照](DESIGN.md) · [V0/V1 记录](STAGES.md) · [项目元数据](project.json)
