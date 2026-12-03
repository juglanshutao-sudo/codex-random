# P03 褶皱罗盘 · 独立最终复验

独立复验人 /root/creative，2026-12-03。冻结提交 `2c25922eb260121f5c63bf366cc531eaaaa9eaad`。将项目文件逐一按 Git blob SHA 校验后复制到隔离目录，在 Linux、CPython 3.12.14 下运行。命令均从项目副本执行。

本项目目录在前一冻结提交 `25919c2f7862d40b7cb3088c3eb72f67736023f6` 与本次提交之间的 Git diff 为空。NumPy 2.3.5，Matplotlib 3.10.8。

## 初审反例

从 evidence/partial/sites.csv 复制原字段，在表头末尾重复 dip_deg，每个数据行末尾加 0；另复制一份，将每条 dec_deg 和 strike_deg 同时加 137，再模 360。分别重跑初审使用的命令。

```sh
python3 -B compass.py scan dupe.csv --out dupe --draws 1 --seed 813003
python3 -B compass.py scan rotate.csv --out rotate --draws 399 --seed 813003
```

重复表头退出码为 2，stderr 为 `compass.py: line 1: duplicate CSV column name`，没有创建输出目录。旋转后的峰仍为 65，近峰带 [64,67]，399/399 个重抽可辨，区间 [63.95,67]。对原表与旋转表逐行比较 141 个 τ₁，最大差 7.77×10⁻¹⁶。坏表拒绝处理，物理等价表保留结果。

## 主流程与出图

```sh
python3 -B spike.py
python3 -B -m unittest -v
python3 -B compass.py experiment --out replay
python3 -B compass.py scan evidence/partial/sites.csv --out my-scan --draws 399 --seed 813003
python3 -B compound.py --out replay/compound
python3 -B figure.py replay replay.png --compound-output rotation.png
cmp replay.png fold-compass.png
cmp rotation.png compound.png
```

10 项测试通过。六组剖面的可辨认数依次为 100、100、100、100、0、0。反向转动 −45° 的 100 套均触边；−30° 的 100 套中 71 套触边，29 套有可辨峰。两幅重建图与提交内文件均逐字节相同。

打开 1767×1116 和 1674×666 两张新图，分别缩至 1050 像素宽检查。主图 B 的 Observed/65% corrected 图例已经移至圆外下方，无遮挡。复合图的同转与反转轨迹、触边组标注和右侧两个峰可区分。主图 SHA-256 为 `c6c6534742fe9bc478244afe63249f4f6714a0145c151f23e51665a0f4a62ed5`，复合图为 `cdfa4875fa7bcb5fdeb2a429be3987bebffc488758b32d86dd1d39cee5fbd0f3`。本轮初审输入和图例问题均已闭环。
