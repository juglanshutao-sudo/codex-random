# 词形落点表 · 工作流终审

**通过。** 冻结版本 `3ed29165`，2026-12-03 UTC，Python 3.12.14。核对基线后在独立临时副本运行；以下行号均为输入文件的物理行。

## 首轮反例

`python -B surface_span.py examples/missing-gap.conllu --format jsonl` 重放“甲 乙”被重建为“甲乙”的原反例。返回 1，首差仍为字符 1、字节 3，诊断已改为第 3 行 token 1 的 MISC，`missing_separator_after`。反向的 `lab-space` 仍正确指出第 13 行 token 1 的多余空格，`separator_after`。词形也改变时未把问题简单归到上一行；项目的独立词形替换测试通过。原维修定位问题关闭。

## 片段导出与来源

```sh
python -B surface_span.py examples/bhojpuri.conllu --sent-id f1-46 --format fragment > fragment.txt
python -B surface_span.py examples/bhojpuri.conllu --annotated --format jsonl
python -B evidence/verify_corpus.py /tmp/p07-fr-gsd.conllu
python -B evidence/verify_bhojpuri.py /tmp/p07-bho.conllu
python -B tests/test_cli.py
```

`f1-46` 的原始导出为 100 字节，与 JSON 恢复片段逐字节相等。换行出现在字符 33、字节 89，来源是第 9 行 token 6 的 `SpacesAfter=\n`，段为字符 [33,34)、字节 [89,90)。结尾没有附加换行。另构造单行重复 `SpacesAfter`，扩展模式在第 3 行报告重复并返回 2。

两份独立缓存的 r2.15 原文件均通过固定 SHA-256 校验。French-GSD 416/416 句精确复原，9,738 个表层词、280 个多词 token 通过原行与双切片核对。Bhojpuri-BHTB 357/357 个基本句匹配，6,665 个词、13,330 个来源段全部通过。280 句的恢复片段与基本文本不同，282 个句内与 165 个句尾显式空白均获复核。17 项项目测试通过。无未闭的首轮事项；结论限定这两个树库及列明的扩展空白约定。
