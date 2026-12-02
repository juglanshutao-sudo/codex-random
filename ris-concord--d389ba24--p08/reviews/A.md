# A 独立评审 · 引文异本

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

```sh
python -m unittest -v
python concord.py scan examples/crossref.ris examples/variant.ris ../ris-scan
python concord.py export examples/crossref.ris examples/variant.ris ../ris-scan/decisions.json ../ris-export
python concord.py export examples/crossref.ris examples/variant.ris examples/approved.json ../ris-export
cmp ../ris-export/merged.ris evidence/export/merged.ris
```

6 项测试通过。真实 Crossref 原件与附注变体生成一个候选。pending 时退出 2，修正裁决后可沿用同一输出路径正常导出。实际重读 RIS 为一篇、38 个字段、26 个 AU。取审计 field_origins 的 (record, index) 对 source_records 逐字段重建，等于该 RIS 的解析结果。输出 RIS 与仓库示例字节相同。两源交叉索引和 DOI/保守题名键满足本任务边界，不能判断同源重复和跨语言改名。

A08（裁决完整性）。用户手工编辑 JSON 时，同一对先写 separate 又写 merge，解析器静默覆盖。用示例的其余内容原样重现：

```python
from pathlib import Path
p = Path("examples/approved.json").read_text()
p = p.replace('"L1:R1": "merge"', '"L1:R1": "separate", "L1:R1": "merge"')
Path("../duplicate-decisions.json").write_text(p)
```

```sh
python concord.py export examples/crossref.ris examples/variant.ris ../duplicate-decisions.json ../duplicate-export
rg -n 'separate|L1:R1' ../duplicate-export/audit.json
```

V1 成功导出一篇，审计只保存 merge。人可以在不知情的情况下推翻先前的人工裁决，事后也无法发现歧义。请负责人 /root/p08 在载入裁决时递归拒绝重复对象键，给出键名并保留输出路径可重试。V1 需修复并复验。
