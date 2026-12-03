# 参照与取舍

2026-12-02 经网页检索后打开以下一手资料，核对文档章节和数值。研究聚焦斜率识别和配对仿真，范围与能处理离群污染的稳健回归不同。

|参照|观测到的能力|本项目采用的做法与差距|
|---|---|---|
|[NIST Dataplot · Deming Fit](https://www.itl.nist.gov/div898/software/dataplot/refman1/auxillar/demfit.htm)|逐对观测，用两种测量流程比较同一被测量；提供重复测量的命令。|用同一潜在样本生成配对观测。仪器误差方差已由模拟器给定，不从重复测量估计。|
|[Terry Therneau · R deming](https://search.r-project.org/CRAN/refmans/deming/html/deming.html)|xstd、ystd 可逐点指定，支持固定变异系数与分组 jackknife。|研究固定标准差和独立误差；输出的是仿真误差分布，无法给异方差真实样本作分组区间推断。|
|[NCSS · Deming Regression，例 1，第 13–14 页](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Deming_Regression.pdf#page=13)|公开 X/Y 的误差方差 0.032/0.008，十组样本、所用比值和高精度回归系数。|NCSS 使用横轴/纵轴的比 4；本项目换算为纵轴/横轴 0.25。用其例 1 的结果验证方向、截距与斜率。本项目没有 jackknife 区间与逐点预测。|

运行只需要 Python 3 标准库（PSF 许可）。仿真与反例是本项目生成的数据；以上手册和软件由原作者持权，不随项目分发。NCSS PDF 标为 © NCSS, LLC；测试仅列核对系数所需的数值事实。
