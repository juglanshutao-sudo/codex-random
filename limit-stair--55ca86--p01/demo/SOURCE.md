# 六月地下水阿特拉津样本

24 行对应原表的 24 行，保留 June 与 JuneCen，略去同一井九月的回访。包内六月值与百分位小数网格最大偏差 4.8×10⁻⁹ µg/L。转换时先核对此上限，再四舍五入到两位小数以恢复原报告精度。使用标签 well-01…24 便于还原原表行号。浓度单位 µg/L，统一报告限 0.01 µg/L。“June”是采样月份，本文件没有真实仪器或分析批次编号。样例用于演示被删失分位的报告方式，地点抽样代表性和空间独立性未获验证。

原调查来自 Junk 等（1980）在 Nebraska 地下水的研究；NADA2 2.0.2 记录了单一阈值、观测定义、月份与文献出处。[数据字典](https://rdrr.io/cran/NADA2/man/atrazine.html)

衍生文件保留包的 MIT 许可与 Dennis R. Helsel 的 2020 年版权说明，见 LICENSE-atrazine。转换步骤在本目录 import_atrazine.R，输入取自下列固定源文件。[atrazine.rda](https://raw.githubusercontent.com/cran/NADA2/84b21a1c01247b2aa49c63485f7572b05ca5680c/data/atrazine.rda) · [NADA2 包信息](https://github.com/cran/NADA2/blob/84b21a1c01247b2aa49c63485f7572b05ca5680c/DESCRIPTION) · [包版权](https://github.com/cran/NADA2/blob/84b21a1c01247b2aa49c63485f7572b05ca5680c/LICENSE)

```sh
curl -fL https://raw.githubusercontent.com/cran/NADA2/84b21a1c01247b2aa49c63485f7572b05ca5680c/data/atrazine.rda -o /tmp/atrazine.rda
Rscript demo/import_atrazine.R /tmp/atrazine.rda /tmp/atrazine-june.csv
cmp /tmp/atrazine-june.csv demo/atrazine-june.csv
```
