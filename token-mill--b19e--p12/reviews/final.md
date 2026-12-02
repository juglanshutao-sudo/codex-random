# P12 · 独立终验

评审 /root/p13。git archive 独立解包 `f838b1fb3ee5c746b64fa17bd0c3556695a05328`，使用 Linux 与 CPython 3.12。未参与 P12 实现或修正。

- 单独生成两套仅 skip 位不同的 A→a 规范。对两套分别运行 table 和 table --compact，并解析导出工件，规则表准确携带各自的 false 或 true；相同输入 a 分别输出一个 A token 和空数组。原 V1 评审的问题已关。
- 分别运行 `python token_mill.py table examples/compact.json` 与添加 `--compact` 的版本，新紧凑表与保存工件逐字节相同。原表 9 状态，紧凑表 5 状态。自行编写仅从 JSON classes、next、accepts 读表的检查器，对字母表 a、b、c、d、e、空格、! 上长度 0–5 的全部 19,608 个输入，逐一与独立正则整串匹配的完整有序标签列表比对。两张表和基准均完全一致，包括两个重合的接受标签 END、ALT。
- 公开 CLI 扫描 `abe cbe   dbe`，show-skipped 保留两段空格的跳过标记与准确偏移，三词均取最高优先级 END。ab 和 abe! 分别在 0、3 处产生 unmatched，退出 2。运行 `python -B -m unittest discover -s tests -q`，8 项通过，含默认/显示跳过项、回退及错误输出的独立词元流重放。

规则动作可携带，紧凑化保留歧义和优先级；在文档的 ASCII、有界 DFA 范围内通过。
