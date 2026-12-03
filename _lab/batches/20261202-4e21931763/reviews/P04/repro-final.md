# P04 独立复现终验 · 评审 C

2026-12-03 UTC，Linux x86_64，Python 3.12.14。以 `git archive d24ef171c830ee274c2e4c47b7d8296901c9ad2f:drum-window--4e21931763--p04 | tar xf - -C "$d"` 将该提交的项目子树解入专属临时目录，后续命令从该目录运行。作者源树未经修改。

**通过。** 四个例子的源数据与混合比例复现，公开分类中的最小最坏后悔依次为 16、0、8、4 拍/圈。独立反例确认第四例结论的适用范围是预先固定一个确定性布局。

从 README 的源布局 phase 3、交换 fork 训练分布及 full 的 `--mix 2,8 --strategy robust` 三种入口运行，再执行 `python study.py --out rerun/exp`、`python verify.py`、`python check_view.py rerun/screens`。四张原始压缩表、summary.json、mixtures.csv、minimax-ticks.csv 和 demo-data.js 用 `cmp` 逐字节核对。138,666 组“布局×配比”、三路径 15 组额外配比、2,885 个相位边界检查通过。Chromium 156.0.8078.79 检查 64 个路径回放和 44 个按配比重求最优的回放、375 px 键盘交互和无横溢；两张重截图完全相同。上轮的六个并列布局反例仍得到留出等待 14 至 46 拍。

此次独立按物理读头逐拍计算四槽例，两个方向上只出现 (1,5) 与 (5,1) 两种等待向量，各有三种布局。扫描包括纯路径在内的 31 种配比，预选确定性布局最坏后悔为 4。若对这两类布局等概率抽签一次，选择独立于工作负载，则两条纯路径的期望等待均为 3，最坏期望后悔降到 2；两个端点均达到该值，区间内部按凸性不超过它。这是扩展决策类别后的反例，符合产品对确定性固定布局的限定。

上轮反例与新增独立程序的运行命令分别为 `python <评审目录>/repro/counterexample.py` 及 `python <评审目录>/repro-final/independent.py`。[独立程序](repro-final/independent.py) · [本次输出](repro-final/output.txt)
