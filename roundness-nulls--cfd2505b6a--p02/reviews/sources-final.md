# P02 · 研究评审 A · 最终复验

项目 roundness-nulls，任务 20261202-cfd2505b6a，冻结提交 fbc8204f5f4b3362163563a11cbeca58f5eb1b76。独立评审者 research_sources。

## 修订界面盲观

先打开冻结树中的 desktop.png、mobile.png。均停在“安装误差对照”，两列依次给出设计与实角的最弱增益、共同频带覆盖和单例 RMS。±2°、0.06 µm 同工况下，桌面显示单例误差降低 0.1512 µm，手机则增加 0.0263 µm；两张截图均给出 48 对的 30 胜、18 负。这能直接区分安装扰动集的设计指标和一次实现的误差，比较表在 390 像素宽内可以读完。
## 验证环境与操作

2026-12-03，Linux x86_64，Python 3.12.14、NumPy 2.3.5、Chromium 156、Playwright。在 /tmp 中由 git ls-tree 和 git show 还原冻结树。操作 `python check_ui.py` 实际通过 1200×810 和 390×844 两种视口。切换种子、误差上界、标定状态及键盘页签均成功，85201 的反向个例和理想标定下 23 胜、25 负均可读。导出的表与浏览器显示同一组条件。

## 文献、设计与读数

Tiainen、Viitala 讨论安装角不确定下的最坏情形选角，Zhong 等讨论三探头谐波抑制，Shi 等将传递函数与不确定度关联。V3 在事先给出的 483 组标称角中搜索，每组有 25 个扰动点、11 个谐波阶。选角函数只读几何。留出时两布局配对共享轮廓、扰动、标准噪声，反演分别使用标称角及仿真给出的理想实角。主比较的 48 对均有 11 个共同阶次，未因删去困难阶次而产生不同的误差分母。[Tiainen、Viitala 原文](https://acris.aalto.fi/ws/portalfiles/portal/44872505/ENG_Tiainen_et_al_Robust_optimization_of_multi_probe_Measurement.pdf) · [Zhong 等](https://www.mdpi.com/2073-8994/14/5/866) · [Shi 等](https://www.sciencedirect.com/science/article/pii/S0141635920310011)

`python run.py experiment --out /tmp/rsacfd/roundfinal` 和 `python verify_robust.py --out /tmp/rsacfd/roundfinal` 成功；robust-held-out.csv 和 paired-v2.csv 与冻结版本逐字节一致。以 seed 85200 的三条原始通道反解，标称布局的标称/理想实角 RMS 为 0.094878890/0.021193585 µm，稳健布局为 0.068573043/0.023658588 µm。

另从 robust-held-out.csv 按 bound_deg=2、sigma_um=0.06、inversion 分组，直接对两列 common_rmse_um 求中位数并比较每行差。48 对未标定中位数依次为 0.20642163、0.19596564 µm，稳健布局 30 胜、18 负；最弱增益仅 19 胜、29 负。理想标定后两列中位数分别为 0.02136807、0.02070410，但逐对的“名义减稳健”中位差为 −0.00010817 µm，正例仅 23 对，验证了文章区分两种汇总量的理由。原来 24 对基线的中位数判据、满阶要求及 73100/73101/73120 三个反向种子已在修订中明确并实际复算。

**判定**　25 点内的几何设计、指定同步单转合成条件下的留出比较和反例通过。主要误差汇总、覆盖、逐对计数均可由原表否证。方案哈希确为 490852eed0f2957ed98dd2ceaf5f89ba31b292f2a3288c6b1732e54f51663d13；`git log -- robust-protocol.json` 与结果的最早可见入库时间同在本轮 V3 提交，能核对两者对应，无法由 Git 独立证明运行前冻结的先后顺序。有限点集、理想实角校正和合成扰动无法证明连续误差域或实机性能。
