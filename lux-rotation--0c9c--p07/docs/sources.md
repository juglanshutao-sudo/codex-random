# 工作流、参照与来源

查阅日期为 2026-12-02。以下资料查阅了网页正文；未运行对方的产品或操作其记录仪。

|出处|实际观察|本项目采用的处理与差距|
|---|---|---|
|美国文物保护学会 AIC 的 Jordan Ferraro 报告纪要|陆军博物馆案例原将蓝羊毛卡分配到柜，反复轮展的同一藏品缺乏累计记录。按对外开放时间估算又漏掉维护和特殊活动。|以藏品为账本主键，开闭馆都计算。此为公开工作实例，尚无本地馆员试用。 [AIC 报告](https://www.culturalheritage.org/blogs/valinda-carroll1/2019/06/30/book-and-paper-a-new-tool-for-managing-cumulative)|
|National Gallery 的 Lux Allowance Calculator|说明页用光照水平、时间与材料规划展期预算，明确须考虑晚间、保安和清洁照明。|本工具接受馆方确定的预算，加入记录仪输入、跨柜归属及不确定区段。团队未对两工具作可用性测试。 [National Gallery](https://national-gallery.github.io/Lux-Allowance-Calculator/about.html)|
|加拿大文物保护研究所的预防性保护框架|建议依展品制定照明政策，监测数据记录仪，并在超标时调整暴露时间或照度。|布展排程可携回可核对的逐区段账本，现场传感器点位及仪器校准仍由工作人员确认。 [Canadian Conservation Institute](https://www.canada.ca/en/conservation-institute/services/preventive-conservation/framework-preserving-heritage-collections.html)|
|Northeast Document Conservation Center 的光伤害指南|给出 50 lux × 10 小时 × 100 天 = 50,000 lx·h，并提醒闭馆时仍可能有照明，各机构自主选取剂量限值。|使用实际小时积分，保留单位和自定预算。未尝试判断材料的耐光性。 [NEDCC](https://www.nedcc.org/free-resources/preservation-leaflets/2.-the-environment/2.4-protection-from-light-damage)|

## 六个真实传感器样本

Luis Candanedo (2016), *Occupancy Detection*, UCI Machine Learning Repository, DOI 10.24432/C5X01N，CC BY 4.0。提取 datatraining.txt 的前六行，只保留日期和 Light 列，增加 office 测点名。原表未带偏移，回放按示例假设补为 +01:00；相对采样间隔保持不变。办公室照度未缩放。研究采集目标为房间占用，演示中的展期、预算及展柜归属均为构造设定。前三方作品只作出处引用。[UCI 条目与许可证](https://archive.ics.uci.edu/dataset/357/occupancy-detection) · [六行数值核对](https://machinelearningmastery.com/time-series-datasets-for-machine-learning/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

原创源码、测试和构造例在本批目录维护。运行使用 Python 标准库的 csv、datetime、zoneinfo、bisect、argparse 与 unittest。
