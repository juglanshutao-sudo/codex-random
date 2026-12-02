# 词形落点表

用一条命令，从树库句号找到原句、缩合词所在的源文件行和两套坐标。适用于核验字符标注、查找标点前多余空格、判断标注转码前后是否逐字一致。Python 3.10 以上，仅用标准库；实际验证版本 3.12.14。

```sh
python surface_span.py examples/french-gsd.conllu --sent-id fr-ud-test_00002
```

在随附法语实句中，第 14 行的 `du` 覆盖两个句法词 `de`、`le`。它的字符区间是 `[63,65)`，UTF-8 字节区间是 `[66,68)`。编辑树库时跳到第 14 行；在字符串中找词时取字符切片；面对 UTF-8 缓冲区时取字节切片。[运行实录](evidence/french-table.txt) · [样本来源与标注许可](SOURCES.md)

## 查句、导出与排错

```sh
python surface_span.py examples/french-gsd.conllu --format text
python surface_span.py examples/french-gsd.conllu --format jsonl > spans.jsonl
python surface_span.py examples/edge-cases.conllu --sent-id lab-space
python surface_span.py examples/edge-cases.conllu --format summary
```

文件参数用 `-` 可从标准输入读入。JSONL 每句一个对象。精确匹配的 `--sent-id` 仅影响选中句的统计和退出码，输入仍读到末尾以检查重名。默认表格列出表层 token，`members` 保存缩合词覆盖的整数节点的 ID、FORM 与行号；`empty_nodes` 记录小数节点。所有行号从 1 起。每句字符和字节坐标从 0 重新计数，右端点取切片时排除。

每个区间以该行 JSON 的 `text`（重建句）为基准。只有 `status=match` 才能直接把区间用于 `reference`（文件内的 `# text`）。`mismatch` 的 `first_difference` 记录共同前缀长度、两侧码点、相关 token ID 和行号；`null` 表示该侧已到句尾。例句 `lab-space` 在“好”后的码点 1、UTF-8 字节 3 多出空格，报告指出应核查前一个 token 的 MISC。损坏范围 `lab-range` 给出重叠的两行。[边界样例](examples/edge-cases.conllu) · [原始输出](evidence/edge-report.jsonl)

| 退出码 | 含义 |
|---|---|
| 0 | 所选句均与各自的 `# text` 完全一致 |
| 1 | 有首处分歧或缺少 `# text`（`unverified`） |
| 2 | 有损坏句、重复句号、读入失败、空文件或找不到指定句号 |

遇到损坏句时继续处理随后的句块，最终退出码取较重者。遇到无法解码的字节时终止并报告输入行，之前已输出的记录仍保留。导出纯文本时，每个可重建句单独占一行，诊断写入标准错误。

## 恢复约定与适用范围

范围行的 FORM 提供一个表层 token。内部整数成员只记录来源，小数节点占用零个表层位置。普通表层词之间补一个 ASCII 空格，前一表层行含 `SpaceAfter=No` 时紧接，句尾省略默认空格。保留输入码点，包括组合附加符与 FORM 内的空格。字符计数以 Unicode 码点为单位；用户可见的字素簇可能含多个码点。

本版本实施基本空格约定。遇到表层行的 `SpacesAfter`、`SpacesBefore`、`SpacesInToken` 时在表格与 JSONL 中保留带原行的提示，它们可能编码原文的额外空格或跨句换行。`match` 仅认证可见的句内 `# text`。本工具检查表层重建所需的列数、ID 顺序和范围，完整句法、增强依存图、NFC 规范性由 UD validator 检查。逐句读取，另保留已出现的句号以检测重名。

## 验证与复现

```sh
python evidence/v0.py
python tests/test_cli.py
```

全量测试使用固定发行版 UD French-GSD r2.15。下载后运行下面两行，复验脚本先核对 SHA-256，再通过命令行接口逐词切回原句、逐行核对源 FORM，并计算两种整数行基线。

```sh
curl -fL -o fr_gsd-ud-test.conllu https://raw.githubusercontent.com/UniversalDependencies/UD_French-GSD/r2.15/fr_gsd-ud-test.conllu
python evidence/verify_corpus.py fr_gsd-ud-test.conllu
```

416 句中，整数行加空格基线复原 14 句；整数行加 `SpaceAfter` 复原 246 句。处理表层范围后，416 句与原文完全一致，9,738 个表层 token 的双切片和原行均已核对，包括 280 个缩合词。统计范围限于这个法语测试集。[全量实测](evidence/corpus.json) · [立项与轮次](evidence/experiment.md) · [参照与需求](SOURCES.md)
