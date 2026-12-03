# P16 藏脊诗排字台 · 独立终审

评审人 systems。2026-12-03 从冻结提交 `fd3fb79c96777a94490ede94c7b471c80d8edbed` 导出项目文件，在临时目录使用 Python 3.12.14 运行。

**决定：通过。** [初审](P16-system-v1.md)的分解重音截词问题已关闭。旧的错误选词会在重开时被识别，新增翼词保留原 UTF-8 文本的码点和行列出处。

- 用上轮原始文件运行 `python -B spine.py compose source.txt F draft.json`，预组 café 和分解形式 cafe 加 U+0301 均报告第一行无解、退出 1。将脊字改成 V，词中含 U+0308 的 naïve 亦被整词排除。把 V1 错误接受的 caFe 和 Ve 两份证书交给 `verify old.json --source source.txt`，两份均拒绝，指出词边界、锚或原文顺序不符。
- 独立创作混合原文，第一行是上述分解形式的 naïve，下一行用 CRLF 接上 `ash dry bulb`。运行 `compose source.txt AB bare.json` 获得 Ash、Bulb，`wings bare.json 1` 只列出右翼 dry，偏移 12。用 `wing bare.json 1 12 extended.json` 加词，`export extended.json proof.txt --notes` 写出 Ash dry / Bulb。外文前缀之后的三个词分别位于 [8,11)、[12,15)、[16,20)，翼词在第 2 行第 5 列。校样指出相邻脊字间的 sh dry 无禁字 a、b。把同一原文位置再分给第二行被拒绝。
- 运行 `python -B evidence/unicode_cli.py`、`evidence/wing_cli.py`、`evidence/workflow.py` 和 `evidence/v0.py`。含连字符和弯撇号时 NFC、NFD 策略相同；示例可经 15 次加翼词生成定稿。两种禁字规则、删翼词、换中心词、伪造偏移与重开导出均通过预期检查，原有 896 个穷举组合仍吻合。范围是英文中心词与英语翼词；本次评估文本和出处，未做读者研究。
