# Alpha 独立评审 · 研究问题与参照

review_alpha，2026-12-03 UTC。冻结提交 `5157a66205bc6bdb2bc1342b2e9620bbffcb8392`，逐文件按 Git blob 核对。data/matrices.json SHA-256 为 `e11e4d3bc78cf6ad30b7e936c32fe8b48159038de0e511861171799a3d1b79d9`。从项目根执行 `python check.py`，7/7；`python reviews/alpha-check.py` 从 160 张输入另用显式 J、一次谱分解和 B+cJ 重建二维地图。[检查代码](alpha-check.py) · [原始输出](alpha-results.txt)

**已有工具。** ape 明确在非对角平方距离加两倍最负根绝对值；本项目输出 c 是根绝对值。stats 的 add=TRUE 使用 Cailliez，其 GOF 依赖特征值质量；不能把 GOF 当成这里有单位目标的距离应力。ecodive 文档确认 Lingoes 保留特征子空间、平移非平凡谱，部分谱算法提高规模上限。三个来源均支持比较两种地图，但均未保证截断后对原始 D 的应力会下降。[ape](https://search.r-project.org/CRAN/refmans/ape/html/pcoa.html) · [stats](https://search.r-project.org/R/refmans/stats/html/cmdscale.html) · [ecodive](https://cmmr.github.io/ecodive/reference/pcoa.html)

**独立对照。** 在每张八点表按两种前两轴地图计算直接欧氏距离和原邻居集合，得到原应力降低/持平/升高为 53/32/75，邻居保持增加/持平/减少为 4/154/2。四环上修正地图对修正目标的误差接近零，但对原目标约 0.4608；直接地图对原目标约 0.2391。一个非简并反例就能推翻“修正从不损害原始目标”的命题；160 个条件共享 32 组基础输入，比例只描述此参数网格。原始到修正的单调映射保住精确排序，二维地图的邻居变化来自截断后坐标伸缩。

**报告缺口。** README 开头称给出两种坐标对两种尺度的误差，但 positive.map_stress_target 与 positive.map_stress_raw 重复；它以该法自己的 target=D 为基准。四环中，原图对 D′ 的应力实际约 0.1835（准确数值见输出），没有直接出现在报告。读者必须自己重算完整 2×2 比较。可分别命名原尺度与修正尺度并交叉输出，论文中常用的误差/邻域问题会更易核对。V3 可补一张有已知来源的实测距离表，可重复说明资料筛选、单位与并列规则；结果是该数据上的检验，不必变号。时间顺序只见版本内登记，本评审不独立认证预登记时间。
