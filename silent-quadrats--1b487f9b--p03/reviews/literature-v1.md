# 听不见的样方 · V1 独立评审

评审者为本批独立审查员 literature，负责问题、已有工作、理论前提、证伪条件与图的盲读。审查提交 `e8f7d1968fd75f6097d38b48463aa8b9fa553e96`。Linux x86_64，Python 3.12.14。用 `git cat-file blob <提交>:<路径>` 逐项取至临时目录。实看 PNG 与冻结图的 Git blob 为 `090451855fd8555b799b27894aafd282fbb08a22`。

**图的初读。** 我先看 `results/likelihood.png`。一访最优值铺成从高占域、低探测到低占域、高探测的整条曲线。四访形成孤立最优点，约 ψ=.65、p=.21。右侧剖面的一访长平台和四访尖峰，解释了两维图的差异。标题明示同一批站点，读者可以比较信息增长。生成 p=.25 与该样本的估计不同。图面尚不能让单独读图的人知道同质、季内封闭与条件独立是假设。

**三项来源与理论核对。** MacKenzie 等（2002）把全零历史写成未占域与占域后连续漏检的混合，并允许随站点和访次而变的概率。unmarked 的 occu 能分别建探测与占域协变量模型，并估计标准误。MacKenzie 与 Royle（2005）在明确目标、设计与成本假设下讨论访问分配。作品的单访乘积脊、双访重检提供额外信息，以及固定 480 次访问的比较，均在较窄的常数模型内有明确来源。固定总访次并不等价于旅行成本固定。[MacKenzie 等](https://webhome.auburn.edu/~grandjb/wildpop/readings/Occupancy/MacKenzie_et_al_2002.pdf) · [unmarked](https://rbchan.github.io/unmarked/reference/occu.html) · [设计论文](https://besjournals.onlinelibrary.wiley.com/doi/10.1111/j.1365-2664.2005.01098.x)

**冻结代码实际运行。** `python -B quadrats.py examples/two_A.csv --first 1` 给出 ψp=.24；对 A、B 各执行 `python -B quadrats.py examples/two_A.csv` 和 `python -B quadrats.py examples/two_B.csv`，分别给 (.4,.6)、(.8,.3)。`python -B experiment.py --out /tmp/lit41/p03-demo` 重现同一 120 站从 18、31 到 48 站被见，四访估计 (.65613122,.20956174)。`python -B qa/check.py` 通过 29 组 × 441 网格逐历史核对。分别运行 `python -B quadrats.py examples/all_zero.csv` 与 `python -B quadrats.py examples/perfect.csv` 验证全零最优轴与完美探测边界。

**模型挑战。** 构造 400 站，200 站从不占域。另 200 个已占域站中一半每访 p=.1，一半 p=.9，两访在给定站点类型后独立。精确期望的 00、01、10、11 数依次为 282、18、18、82，组成 `history,count` 两列。执行 `python -B quadrats.py /tmp/lit41/p03-heterogeneous.csv --out /tmp/lit41/p03-heterogeneous`，得到单峰内部解 ψ=.30487805、p=.82。与生成模型 ψ=.50 相差 −.19512，但同质模型能精确重现这四项期望数。这从观测等价性解释了有明确峰值时，为何仍要检查同质假设。

预登记的 A/B 分辨、有限样本条件和按设计比较的解释成立。建议将上述双组数据与同质数据并列，并在读图时明确需要哪些假设。拟用缺访数据时，缺访与潜在状态是否有关也须由调查设计说明。此次未验证带协变量模型、野外测量、非可忽略缺访或误报。
