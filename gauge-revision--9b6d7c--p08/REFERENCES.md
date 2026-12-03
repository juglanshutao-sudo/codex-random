# 来源、需求与比较

| 实际核对的资料 | 可查证的细节 | 对本项目的约束与差异 |
|---|---|---|
| [USGS ADAPS §6.4.5，第 404 页](https://pubs.usgs.gov/of/2003/ofr03123/6.4rdb_format.pdf#page=5) | 圣约翰河站 01010000 的 5.0 表列出 INDEP、DEP、STOR；13 行从 0.50 ft / 80 ft³/s 至 0.62 ft / 110 ft³/s，仅首尾标星，原展开为 logarithmic。 | 原样转录每个展开格点至 5_0_excerpt.csv；非格点水位的线性插值是本项目明确标注的约定。V0 对照了跳过中间行的结果。 |
| [USGS 已批准水文资料修订指南，地表水章节](https://water.usgs.gov/osw/RevisionsGuidance.html) | “Revision due to change in stage-discharge rating or shift” 给出 (Qnew−Qold)/Qold×100，区分受影响水位范围，正式改订还需与相关测流的最大不确定度比较。 | 实际需求是定位并记录受影响的已批准时段。程序给出变化样本、差幅和时段，工作人员可另依其测流精度判断何时正式标记 Revised。 |
| [USACE CWMS Rating Editor，Rating Data / DeltaQ / Shifts](https://www.hec.usace.army.mil/confluence/cwmsdocs/cwmsum/3.4/cwms-rating-editor/rating-editor-tabs) | 编辑器展示生效日期与格点；DeltaQ 比较同一曲线上前后水位的流量；Shifts 解释基础表水位偏移。 | 本复算的 delta_q 比较同一时刻两个版次，和该编辑器的相邻水位差有不同含义。结果同时附两版格点，时段表保留生效期。 |
| [USGS dataRetrieval，readNWISrating 的返回列](https://doi-usgs.github.io/dataRetrieval/reference/readNWISrating.html) | base 有 INDEP / DEP / STOR，exsa 附 SHIFT，corr 给 CORR 及 CORRINDEP；接口取当前率定。 | 适配历史档案以用户保存的最终展开表为准；需要先核对各列含义，只导入可直接查流量的两列，不用当前表追溯替代旧版，不重新应用 SHIFT。 |

离线示例的真实依据还包括 ADAPS §6.4.4 的 320 号实测（水位 4.00 ft，流量 4190 ft³/s）。现场数据与教学修订的区别见 examples/field-check/README.md。原表百分比未作为本站阈值移植。

同类历史项目可按项目名称核对任务边界。“一条断面的流量”由垂线和流速估算现场断面流量，“盐峰流量簿”用示踪剂质量和电导峰反演一次流量，本项目比较多份已展开的率定安排和一列水位的历史改订。
