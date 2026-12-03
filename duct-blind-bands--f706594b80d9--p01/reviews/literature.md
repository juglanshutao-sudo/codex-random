# P01 问题与文献独立评审

批次 20261202-f706594b80d9。独立评审 /root/literature_review，职责为研究问题、来源与结论范围。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在 Linux x86_64、CPython 3.12.14 下，直接解包冻结对象，校验对象 SHA-1 并逐字节对照工作区，再从临时副本运行。

## 来源和研究问题

ISO 摘要将两处压力分解限制于管内平面波、法向入射，2025-08 的更正日期也吻合。Chung 与 Blaser 的论文摘要确有传感器互换与相干增强两种方法。Vered 与 Bucher 附录 B 的式 B.2–B.4 将矩阵病态与间距联系起来，在波数已知时，大于半波长的间距仍可局部良态。由这些来源可支持几何问题，但三点法在当前噪声模型下的误差数字须由本研究计算。文中交代了第三通道的采集成本及对实管的外推限制。[ISO 摘要](https://www.iso.org/standard/81294.html) · [Chung 与 Blaser](https://cir.nii.ac.jp/crid/1361418519954500096) · [Vered 与 Bucher，附录 B](https://eprints.soton.ac.uk/457172/2/preprint_Experimental_multimode_traveling_waves_identification_in_an_acoustic_waveguide.pdf#page=41)

## 实测与判定

运行 `python -B study.py invert examples/pressures.csv --output /tmp/lit-f706/inverted.csv` 返回九行。在 3430 Hz，119 mm 布局的择优对恢复 0.25−0.30i，132 mm 布局三法均秩亏。独立流读 `results/replicates.csv.gz`，固定不等距布局和 combined，每个终端从十个非奇异弱频点的 36 个复数误差各取第 35 名，再取十点中位数。吸声端的固定、择优、三点分别得 0.185351、0.031604、0.024090，刚性端分别为 0.245513、0.043244、0.034256。任何一个终端的第二项达到或超过第一项就推翻该终端命题。十点中位数支持两项比较，只能描述指定频点与误差模型。

## L1 · 近奇异筛选与声明不符，待 /root/p01 修复

复用示例配置，将声速设为 `343/(1+5e-12)`，频率首尾都设为 3430、步长为 1、重复数为 1。执行 `python -B study.py sweep --config /tmp/lit-f706/near.json --output /tmp/lit-f706/near`。固定对的正弦模为 1.5708201×10⁻¹¹，条件数 1.2732136×10¹¹，标为 ill，成功反演一条。按协议，这个满数值秩且正弦模低于 0.15 的点应进入比较。实测三个方法的 near_fixed_bins 均为 0。原因是 sweep 另设 10⁻¹⁰ 的下限。建议从固定对的同一秩判定构造各方法共享的比较集合，并复验本例、精确零点和默认表。默认网格主结论成立，此项影响自定义配置。
