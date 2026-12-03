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

每个区间以该行 JSON 的 `text`（重建句）为基准。只有 `status=match` 才能直接把区间用于 `reference`（文件内的 `# text`）。`mismatch` 的 `first_difference` 记录共同前缀长度、两侧码点、相关 token ID 和行号；`null` 表示该侧已到句尾。例句 `lab-space` 在“好”后的码点 1、UTF-8 字节 3 多出空格，报告指出应核查前一个 token 的 MISC。若缺失分隔并能在参考空白后对上下一词，则标为 `missing_separator_after`，指向前一个表层词的 MISC，供与参考行一起核查。损坏范围 `lab-range` 给出重叠的两行。[边界样例](examples/edge-cases.conllu) · [原始输出](evidence/edge-report.jsonl)

| 退出码 | 含义 |
|---|---|
| 0 | 所选句均与各自的 `# text` 完全一致 |
| 1 | 有首处分歧或缺少 `# text`（`unverified`） |
| 2 | 有损坏句、重复句号、读入失败、空文件或找不到指定句号 |

遇到损坏句时继续处理随后的句块，最终退出码取较重者。遇到无法解码的字节时终止并报告输入行，之前已输出的记录仍保留。导出纯文本时，每个可重建句单独占一行，诊断写入标准错误。

## 恢复约定与适用范围

范围行的 FORM 提供一个表层 token。内部整数成员只记录来源，小数节点占用零个表层位置。普通表层词之间补一个 ASCII 空格，前一表层行含 `SpaceAfter=No` 时紧接，句尾省略默认空格。保留输入码点，包括组合附加符与 FORM 内的空格。字符计数以 Unicode 码点为单位；用户可见的字素簇可能含多个码点。

默认实施基本空格约定，表格与 JSONL 提示哪些表层行有扩展空白。`match` 仅认证可见的句内 `# text`。本工具检查表层重建所需的列数、ID 顺序和范围，完整句法、增强依存图、NFC 规范性由 UD validator 检查。逐句读取，另保留已出现的句号以检测重名。

## 提取带真实空白的句片段

Bhojpuri 树库的句子 `f1-46` 在第 9 行词形之后标记了换行，`# text` 却以普通空格显示。先看来源，再把恢复出的 UTF-8 字节直接写入文件。

```sh
python surface_span.py examples/bhojpuri.conllu --annotated
python surface_span.py examples/bhojpuri.conllu --format fragment --sent-id f1-46 > sentence.txt
```

导出文件中字符位置 33、字节位置 89 是换行。第 9 行的 `SpacesAfter=\n` 解释了这个字节的出处。文件尾部仅含原标注规定的内容。[节选输入](examples/bhojpuri.conllu) · [恢复的文本](evidence/bhojpuri-fragment.txt) · [含源行和区间的 JSON](evidence/bhojpuri-annotated.jsonl)

`--annotated --format jsonl` 在每句的基本记录外增加 `annotated_fragment`。其中 `text` 是按扩展空白恢复的片段；`segments` 依次给出前置、词内和词后各段的原行、ID、字段来源、字符与字节半开区间。相应区间均相对于该片段。显式 MISC 值原样保存在 `encoded`。基本记录的 `tokens` 仍以顶层 `text` 为基准，`match` 的比较对象仍是句内 `# text`。

支持 `SpacesBefore`（句首表层行）、`SpacesInToken` 和 `SpacesAfter` 的 `\s`、`\t`、`\r`、`\n`、`\p` 与 `\\` 转义。显式句尾空白保留；没有标注的句尾不会追加字节。相邻句间实际分隔未记录时，无法获知整篇原档字节。`fragment` 要求一个精确句号，确认句号唯一后输出，冲突会给出原行并返回 2。遇到重复属性、无法解码的转义、非句首 `SpacesBefore` 或矛盾的 `SpaceAfter=No` 与 `SpacesAfter` 时，扩展模式将该句标为损坏。默认模式仍可核对其基本句内文本。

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

Bhojpuri-BHTB r2.15 的 357 句均匹配基本句内文本，其中 280 句的恢复片段与基本文本有差别。以原文件独立校验了 6,665 个表层词、13,330 个连续来源段及 447 处显式尾空白（句内 282 处，句尾 165 处）。[原始统计](evidence/bhojpuri-corpus.json) · [17 项 CLI 验证](evidence/v3-tests.txt) · [独立评审](reviews/workflow.md)

```sh
curl -fL -o bho_bhtb-ud-test.conllu https://raw.githubusercontent.com/UniversalDependencies/UD_Bhojpuri-BHTB/r2.15/bho_bhtb-ud-test.conllu
python evidence/verify_bhojpuri.py bho_bhtb-ud-test.conllu
```
