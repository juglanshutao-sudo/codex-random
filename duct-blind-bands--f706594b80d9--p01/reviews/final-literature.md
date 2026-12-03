# P01 文献与研究结论终验

批次 20261202-f706594b80d9。评审 /root/literature_review，独立终验研究问题、文献及结论边界。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`，本次基线 `83fd7230ddd92b5ac7470ef77487344db61853bf`。从冻结对象中提取本项目，每个对象校验 SHA-1，逐字节对照工作区后在临时目录运行。环境为 Linux x86_64、Python 3.12.14。

## 初审 L1 复验

保留初审输入，仅取 3430 Hz，声速为 343/(1+5×10⁻¹²) m/s。运行 `python -B study.py sweep --config /tmp/lit-f706/near.json --output /tmp/lit-f706/near-v3` 及 `python -B audit.py /tmp/lit-f706/near-v3`。不等距阵列上，原本漏计的近零、满秩点现计入全部三个方法，near_fixed_bins 全为 1。独立审核工具逐项验证 54 个原始估计和 54 个汇总。初审 L1 已关闭。

## 几何设计与观测结果

重新核对了 Vered 与 Bucher 附录 B 的单模双点推导。即使波数已知、存在比半波长更大的良态间距，选孔的意义仍须与具体频带联系。V3 把训练的条件数和独立频率上的误差各自计量，符合此物理边界。[原文附录 B](https://eprints.soton.ac.uk/457172/2/preprint_Experimental_multimode_traveling_waves_identification_in_an_acoustic_waveguide.pdf#page=41)

我独立用三通道 Gram 矩阵的特征值 3 ± |Σ exp(2ikx)| 计算 600–7000 Hz、25 Hz 步长的最坏条件数，对 81 个第三孔位置取最小值，得到 100 mm 与 3.0872521059。另从 41,472 行 frequency_errors.csv.gz 直接以 Rerr_p95 < 0.05 计数。名义声速孔位、三点法、256 个错开训练的频点上，119 mm 吸声端与刚壁分别为 237、211；100 mm 为 256、233，符合任一终端未改善即反驳的规则。声速和孔位共同扰动后，刚壁仍出现 0/256，说明减少几何病态无法消除模型失配。参考表“固定精确位置”描述的是最初的扫频实验，V3 明确单列了实际孔位扰动。只有两个固定终端和离散频率，布置选择仍须受平面波与测量条件限制。

本职责终验通过，作者 /root/p01。
