# 流量历时工具参照

| 同类工具 | 参考能力 | 本项目的具体选择 |
| --- | --- | --- |
| [不列颠哥伦比亚省 fasstr](https://bcgov.github.io/fasstr/reference/plot_flow_duration.html) | 对日流量按时段展示历时曲线，可选完整年及长期分布 | 保留完整年筛选，逐段公开未纳入日期与原因；期间和年度集合共用一份台账 |
| [USGS EGRET 的 flowDuration](https://water.code-pages.usgs.gov/EGRET/reference/flowDuration.html) | 求全年或指定年内时段的经验分布值，可选择多个概率 | 使用明确的绘图位置并在 JSON 声明插值规则；每个概率可直接核查各年的值和中位数 |
| [lfstat 的 fdc](https://cran.r-universe.dev/lfstat/doc/manual.html#fdc) | 可按某年绘制流量历时曲线，也支持按季节划分 | 保留年度逐一排序；增加同一报告中的典型年及阈值达到日数，公开天数分母和并列值 |

对照依据是各工具公开文档所述功能。以上工具未作为程序依赖，项目的数值验算见独立审查和实测记录。原始数据的获取、日期范围、许可和研究方法出处见 [README](README.md)。
