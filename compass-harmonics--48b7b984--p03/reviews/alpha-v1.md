# Alpha 独立评审 · 方向、轴向与功效

review_alpha，2026-12-03 UTC，冻结提交 `4dcc4fd05c2e7ea2e22e694c7d19633504ea94a0`，data/design.json SHA-256 为 `796129295e94c04a33cbc5b6db3bb12c7329887255e22d94f0f76b04ec1bdb17`。快照内执行 `python -B verify.py`、`python -B compass.py counts 4 0 4 0`、`python -B compass.py power 12 3/8 1/8 3/8 1/8`。前者包括 n≤7 逐串穷举和 225 行二项式核对。8 步见证 p 值 1 和 1/128。另执行 `python -B reviews/alpha-check.py`，以逐步格点概率递推替代按计数枚举，复核 12 步实际大小和功效。输出每项依次为实际大小、功效、下一得分、边界接受拒绝随机化概率、等大小功效。[独立脚本](alpha-check.py) · [输出](alpha-results.txt)

Berens 2009 用神经生理实例说明圆周分析工具箱，未把四方向独立轨迹作为实测证据。circ_axial 的角度乘 p 再模 2π 对应倍角将东西合并；circ_rtest 明确用 R²/n 及指数近似计算尾率，四点均匀零分布应由本实验另行校准。三项源于同一个工具箱，前两条不能算独立数值预言。[JSS 论文](https://www.jstatsoft.org/article/view/v031i10) · [倍角实现](https://raw.githubusercontent.com/circstat/circstat-matlab/master/circ_axial.m) · [Rayleigh 实现](https://raw.githubusercontent.com/circstat/circstat-matlab/master/circ_rtest.m)

两种备择在 q=1/2 与 1 的胜负换边及各超 10 个百分点获独立支持。轴向统计量完全由水平步数决定，h 固定时功效与 q 无关。等名义 5% 的两个实际大小为 0.047735 与 0.038574；因此本结果的差距混合了得分敏感性和离散拒绝域的保守性。独立将下一得分层随机化，令两种检验零假设拒绝率都等于 0.05，端点换边仍在，本结果在提供的中间 q 处可直接对照。这是 V3 可以交付的公平对照；保留非随机原方法作为实际使用规则，给出各层混合概率。当前只在四个等概率原生方向、独立且固定 n 下成立，不支持连续角或自相关轨迹，也没有检验看过结果再选统计量后的整体误报率。
