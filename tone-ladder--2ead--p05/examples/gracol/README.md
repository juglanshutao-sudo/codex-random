# 公开特性数据 · CGATS TR 006

ANSI CGATS/GRACoL TR 006-2007 描述美国 1 级涂布纸的 GRACoL 打样及印刷特性。数据著作权来自 NPES（2007）；原文件允许使用数据制作衍生物并要求标明技术报告。此处仅收录黑色单通道的 28 个色块的编号、K 输入与 XYZ_Y，共 21 个不同阶梯；色标中同一输入的多个位置照原表保留。[ICC 特性数据注册页](https://registry.color.org/cmyk-registry/cgats_tr_006)

取本环境公开数据副本 `/usr/share/color/icc/TR006.ti3`（SHA-256 `6f78251a2e632ce937d71eae83f4db6e5b56d259ebb55e895969a109748c2717`）。保留 C=M=Y=0 的行。原数据是 D50、2° 观察者、0/45、白底色度数据。为核验明度反射率通道，取 `D_Y = −log10(XYZ_Y / 100)`。它与 Status T/E 密度计读数的响应函数不同。表内“原稿输入=制版输入”的约定表示按原特性数据 K 值索引响应；没有记录物理版上网点测量。实例中的批号、样张名是来源分组标记。源数据没有可独立留出的样张编号，也没有施用此补偿表后的复印。

```bash
python examples/gracol/extract.py
python tone.py examples/gracol/reference.csv --out build/gracol-reference
python verify_lut.py build/gracol-reference
```

第一条命令可用随附 [black-y.csv](black-y.csv) 重建派生输入。在装有相同源文件的系统上，可额外使用 `python examples/gracol/extract.py --ti3 /usr/share/color/icc/TR006.ti3` 重抽录。两种路径均已核对输出。参考表 0%、50%、100% 三个阶梯的 XYZ_Y 分别为 87.62、27.87、1.90。代入 `100×(87.62−27.87)/(87.62−1.90)` 得 69.7036864%，可直接与 [curve.csv](../../evidence/v3-reference/curve.csv) 的 50% 行对比。
