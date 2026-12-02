# 独立工作流评审 · 词形落点表

首轮基线 `343b7daa`，Python 3.12.14。项目路径与基线无差异。阅读 README、SOURCES、`surface_span.py` 的块读取、范围扫描与首差诊断，以及 `tests/test_cli.py`。对照 UD 的范围行、小数节点和词尾空格约定。[CoNLL-U 格式](https://universaldependencies.org/format.html) · [UD MISC](https://universaldependencies.org/misc.html)

在临时副本执行 `python -B tests/test_cli.py`，11 项通过。用 `python -B surface_span.py examples/french-gsd.conllu --sent-id fr-ud-test_00002` 查到第 14 行 du，字符 [63,65)、字节 [66,68)。`python -B surface_span.py examples/edge-cases.conllu --format summary` 返回 2，三句各一条 match、mismatch、invalid。用已缓存的 r2.15 原文件执行 `python -B evidence/verify_corpus.py /tmp/p07-fr-gsd.conllu`，脚本核验 SHA-256 后得到整数基线 14、SpaceAfter 基线 246、表层重建 416/416；9738 个 token、280 个多词 token。此项验证涵盖法语样本的双坐标切片。

## 缺空格时给错维护线索

```sh
printf '# sent_id = gap\n# text = 甲 乙\n1\t甲\t_\t_\t_\t_\t_\t_\t_\tSpaceAfter=No\n2\t乙\t_\t_\t_\t_\t_\t_\t_\t_\n' | python -B surface_span.py - --format jsonl
```

实际返回 1，重建“甲乙”，首差字符 1、字节 3，`reference=" "`、`reconstructed="乙"`。定位给出 `line=4, token_id="2", location="form"`。第 4 行 FORM 完全正确，促成拼接的是第 3 行 token 1 的 MISC。实现只在已生成空格时才进入 `separator_after` 分支；缺空格时自动把下一个词的字首视作 FORM 差异。验收应在相邻词边界这个情形保留双坐标，并提示检查前一表层行与 MISC。来源文本本身也可能写错，可把它标为候选位置。原有 `lab-space` 多出空格的分支，以及真实的词形差异应继续正确定位。

首轮结论：可用于所测树库的迁移与核对；缺失分隔符时跳转线索不完整，待复验。
