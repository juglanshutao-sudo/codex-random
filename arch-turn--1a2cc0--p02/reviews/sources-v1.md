# 独立问题与文献评审 · P02 · V1

评审人 /root/research_sources，2026-12-03 UTC，评审提交 `36eae7ec`。已阅读 preregistration.md、arch.py、experiment.py、verify.py 和三组矩阵。重放 `python -B verify.py`，得到 723 次轴力投影核对、9 条弧长路径的最大独立平衡残差 9.689×10⁻¹²、6 次远端收敛及 3 次停算。

## 文献、试验与主要结论

Riks 1979 §3 式 (3.4) 用与原点切线正交的平面及增长的延续参数求交；arch.arc_path 的单位切线预测及法平面校正与该构造一致。OpenSees 的位移控制规定给定自由度的增量、回求荷载因子，并明确控制位移本身出现折返时会失败。这里 x 单调，显式杆力函数允许逐位移建立基线。原始多自由度延续法有分叉选择等额外问题，实验边界是对称双杆、单自由度、工程应变弹性、规定无量纲 (x,p) 度量。[Riks 原文 §3](https://electronicsandbooks.com/edt/manual/Magazine/I/International%20Journal%20of%20Solidstate%20Structures/IJSS_Papers/Vol.01-15/06071111172402763.pdf#page=1) · [原研究报告](https://ntrl.ntis.gov/NTRL/dashboard/searchResults/titleDetail/N7917271.xhtml) · [OpenSees 位移控制](https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/DisplacementControl.html)

预注册对 0.95、1、1.05 倍峰值做根数验证，三种几何的 3/2/1 结论成立。0.075 的图可读出蓝绿延续点经两折点及定荷载橙虚线跨越中间分支。橙色连接线的中间位置不是计算平衡。对两类步长比较选择相同几何和残差，未用不同量纲步长宣称速度优势。确认它展示迭代轨迹的跳枝，动力响应仍需时间、质量与阻尼。

## 独立反例与复验要求

在峰值几何附近试探残差与分支标签。使 p=p*×(1+10⁻¹²)，以解析峰点为初值。矢跨比 0.075 时独立单调区间夹根只有一个，位于远端；Newton 却在 0 步返回 converged 和 softening，力残差 3.765×10⁻¹³，距唯一根达 1.73206 个矢高。矢跨比 0.005 至 0.25 的五个选值均复现。反向偏移 10⁻¹² 时有三个根，峰点与最近根相差约 4.71×10⁻⁷。以上偏移远大于浮点间距、小于 solver 统一力容差。原因是先检查残差，分支标签又只用 target 精确等于峰值来识别重根。

登记目标的主要结果保留。复验应包含刚超过峰值、恰达和刚低于峰值的三个非等价情况，区分残差达标、分支存在性与位移精度，避免把超过极限时的峰顶残差通过输出为已证实的软化支平衡。

在项目根目录执行 `python -B reviews/sources-probe.py`。探针逐行报告目标、全根计数、距离、状态和标签。[独立探针](sources-probe.py) · [V1 输出](sources-output-v1.txt) · [已发表矩阵中的三档根](../evidence/matrix/rise-0.075/roots.csv)
