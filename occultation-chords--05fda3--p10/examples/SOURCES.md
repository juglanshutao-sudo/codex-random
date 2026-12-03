# 样例来源和换算

`mirror.json` 为本项目原创解析例。真实参照来自 SORA 0.3.3 文档中显示运行版本 0.3 的 *Occultation Class* 教程，天体为 10199 Chariklo，日期为 2017-06-22。示教用接触误差经作者放大；Hakos 光变文件的归一化通量恒为 1。此例检验几何和教学记录的传递。[教程单元 7、18、21、24、27、40](https://sora.readthedocs.io/latest/guidelines/occultation.html)

- `sora-anchors.csv` 摘录单元 18 各站的初末时刻与相应 f、g（表格精度 0.01 km）。令初末距离参考时刻的秒数为 t₀、t₁，先求 v=(p₁−p₀)/(t₁−t₀)，再求 p(0)=p₀−v·t₀，得到 `chariklo.json` 的站位和相对速度。
- `sora-contacts.csv` 两列时误取自单元 7；独立真实投影坐标取自单元 21。该坐标对应单元 27 的站钟修正**之前**。验证程序用原始 UTC 计算残差。主报告采用单元 27 的修正，正弦端点的硬容差取单元 7 时误的三倍，以观察较宽候选族对阴性曝光的敏感性。
- Hakos 采用仓库中原始文件的第一列 JD (UTC) 和教程的 1 秒曝光。用十进制算术将每个中点换算为相对 epoch 的秒数 `(JD−2440587.5)×86400−1498166480`，逐帧加减 0.5 s。文件共 400 行，原始文件 SHA-256 为 `af6a2c0818095441f4849f3c648bb9032ca8b02aa66f188ba4e839f9b27cf53e`。本例检测阈值 0.1 s 由项目给定。[固定版本逐帧数据](https://github.com/riogroup/SORA/blob/63a1b2df3db2f54fc2b5c7f555aa03936446b716/docs/guidelines/input/lightcurves/lc_example_5.dat)
- `sora_compare.py` 按该版本 `step='exposure'` 的采样规则，自首帧中点至末帧中点以 0.1 s 为步长，保留落在曝光开区间的采样点；由逐点椭圆内外式独立判断排除。此对照在两种方法间固定本地轨迹、实际曝窗和候选集。教程采用自己的蒙特卡罗解集与星历。[参照算法](https://github.com/riogroup/SORA/blob/63a1b2df3db2f54fc2b5c7f555aa03936446b716/sora/occultation/utils.py)
- SORA 的软件和随附文档采用 MIT 许可。[原版权与许可](https://github.com/riogroup/SORA/blob/63a1b2df3db2f54fc2b5c7f555aa03936446b716/LICENSE) · [随附文本](SORA-LICENSE.txt)
