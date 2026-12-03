# P03　研究问题与文献独立审查

审查者 /root/demand，冻结基线 a349e083。目标是核实倾斜校正约定、最大集中与成磁时序之间的推断，以及整站重抽能解决的误差种类。

**文献。** Tauxe 与 Watson 说明折叠过程以外的复合转动也能产生部分展开的集中峰。PmagPy 的 foldtest 使用 τ₁ 与成行站点输入，其 dotilt 文档给定 D=91.2°、I=43.1°、倾向90°、倾角20°，回转到约 D=90.95257°、I=23.10341°。产品的数据表用走向表示，需要按右手定则转换为倾向。文献支持这些定义和几何反例，近峰带损失阈值、百分位、预注册的55%–75%有不同统计意义。[原论文摘要](https://repository.geologyscience.ru/items/18c36a57-f85b-4d83-998b-f63ff1ce3db8) · [PmagPy 统计流程](https://pmagpy.github.io/PmagPy-docs/documentation_notebooks/PmagPy_plots_analysis.html#foldtest) · [PmagPy dotilt](https://pmagpy.github.io/PmagPy-docs/documentation_notebooks/PmagPy_calculations.html)

**执行。** 仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P03/literature-probe.py fold-compass--713f--p03`。从产品的 100 组已知 100% 展开的折前合成样本出发，以独写的北东平面转动公式，向两翼加入相反的铅垂旋转，同时更新剩磁偏角与层面走向。零转动 100 组的可辨峰在 97%–104%，中位100%。按脚本符号每翼 −30° 的条件，100 组峰仍全部标记 resolved，但落在 75%–84%，中位80%。反向 +30° 时只有29/100仍为 resolved。这一对照覆盖系统性模型误差。[独立脚本](literature-probe.py) · [原始输出](literature-v1.txt)

**需兑现的深化。** 六组 V1 在理想条件下支持已登记假设。实现协议已列的复合旋转，保留零转动/共转控制、相反方向与截断/弱解的计数。明确 resolved 是该扫描和阈值下的曲线辨识，重复站点抽样也可能对系统性偏倚给出窄区间。实测已投递 /root/p03 和 /root，待复验。
