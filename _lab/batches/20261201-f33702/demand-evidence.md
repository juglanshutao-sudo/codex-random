# 九项需求依据的独立核查

复核人 `/root/research_review_a`，2026-12-02。按项目说明书 §5.2 核对实际服务对象、已有做法、困难和可以检查的改善。下列链接均在此次复核直接读取。每个来源支持的活动和工具本身的使用情况分别判断。

| 槽位 | 已有任务与直接依据 | 本项目可检查的改善及证据边界 |
| --- | --- | --- |
| P05 | 乐谱编辑在 XML 往返后追查跨小节延音线丢失。2025-02-12 的记录附实际复现步骤。[MuseScore #26453](https://github.com/musescore/MuseScore/issues/26453) | 给定交付 XML 可以定位声音和印刷两类端点。未实测编辑节省的时间。 |
| P06 | 公交数据维护人员核对节日服务日历；手册记录 Labor Day 停运却仍在数据中排班的例子。[N-CATT 核查手册，第 7 页](https://n-catt.org/wp-content/uploads/2025/09/GTFS-Checklist-Final.pdf) | 用已有 Cairns 快照逐线路溯源节日班次差异。离线联查的便利性属推断，静态数据不能证明实际出车。 |
| P07 | Bibliotheca Philadelphiensis 的实际编目过程以模型生成册帖公式、馆藏图；馆目有缺叶、替叶和未知对折关系。[VisColl 的项目说明](https://viscoll.org/collation/) | 带出处的样本可由缺叶编号查到具体叶位并保留不确定性。没有馆方试用记录。 |
| P08 | 剑桥 NRICH 要求学生设计并检查非传递骰组，其教师说明要求试验及讨论骰面如何选择。[NRICH Dicey Dice](https://nrich.maths.org/problems/dicey-dice) | 按约束出骰组、逐面复核胜率，并生成纸模。直接支持的是数学教学/自制骰子活动，商业桌游作者对库存优化或印刷流程的需求是推断。 |
| P09 | 木工社团已有用片数、内外径及实测锯缝估算车削条料长度的计算流程，还有为备片留料的提示。[Des Moines Woodturners 工具](https://www.dmwoodturners.com/?page_id=90) | 可从示例生成短料分配、锯缝损耗和拼样。多块短料的审计是作者的扩展，尚无实锯或工坊试用证据。 |
| P10 | TensorFlow 官方教程以真实 Auto MPG 教授连续回归、数据拆分、预测和误差评估。[TensorFlow 回归教学](https://www.tensorflow.org/tutorials/keras/regression) | 可经导出模型与逐行审计演示时期迁移对区间覆盖的影响。教程本身不证明教师已要求这个定制课程，也不说明现代汽车的油耗。 |
| P14 | 制作者 Stanley 明确说过去为重复的钟表轮系计算写过临时 Perl 脚本，因为找不到旧脚本而开发计算器。[原作者记录](https://incoherency.co.uk/blog/stories/clock-gear-train-calculator.html) | 可根据实物份数查不同级数下误差、物料见证和最早达标级数。没有实际装入钟表的实验。 |
| P15 | 公开 TinyKV 课程实际要求批量写和快照读；SQLite 公布模拟崩溃核对事务原子性的测试流程。[TinyKV 作业](https://raw.githubusercontent.com/talent-plan/tinykv/course/doc/project1-StandaloneKV.md) · [SQLite 测试文档](https://www.sqlite.org/testing.html#crash_testing) | 在小文件中观察提交边界和重放结果。课程并未要求使用本项目的日志格式，实测进程被终止不能替代断电耐久实验。 |
| P16 | Fairfield 实验要求学生先看主尺零线，再对齐游标刻线，自测并练习读数。[物理实验讲义](https://angelabi.github.io/GenPhysLaboratory/verniercaliper/) | 纸尺和区间反解让学生可核验多个候选读数；纸模在真实课堂的效果和实际打印精度尚未测量。 |

九个项目均有可具体指认的既有任务，并可按表中范围计入。五项有明确专业实务场景，四项直接证据为教学活动。没有把论文引用、仓库有星数、制作者采用、商业需求或现场试用当作推定事实。

2026-12-02 首轮扫描在本地批次树找到所有 16 份 project.json、README、演示和阶段材料，已登记的评审入口都指向文件。遍历各项目 README 和评审入口所链接的相对路径，均可解析。首轮时 P10 仍处独立复验，待补评审入口。此前的远端整合快照 `ddc60f55554aa69267e7d85023aaf05df6193871` 已有全部 16 个目录，P02、P04、P10、P12–P16 的评审入口尚待最终合并；这是一份中途状态记录，最终收据应引用完成合并后逐一重检的提交。

最终回读确认默认分支提交 [a225b3765836](https://github.com/juglanshutao-sudo/codex-random/commit/a225b37658368f19510e9e73b6a303394fcf8e88) 下，16 个项目的 README、演示、阶段记录和独立评审入口均可读取。
