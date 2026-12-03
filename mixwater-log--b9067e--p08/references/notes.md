# 数据出处与对照

访问日期 2026-12-02 UTC。项目代码、用水单、工具说明及练习数据为本项目原创，按 MIT 许可使用。出版资料保留各原作者权利。项目保存少量温度事实和出处链接，未附网页正文、照片或教材 PDF。[代码与原创材料许可](../LICENSE)

| 查看对象与方式 | 直接观察 | 本项目采用的做法与差距 |
|---|---|---|
| 在线打开 King Arthur Baking 专业指南的两张表。[Dough Temperature](https://www.kingarthurbaking.com/pro/reference/dough-temperature) | 计划表给出直揉 58°F、有种 67°F。校准表给出 24 和 28 Δ°F。四因素计划表用另一个给定因素 26 Δ°F。 | 保留五个独立算例的语义，逐项验算。读者实际机器需自己采集数据。 |
| 在线打开 Barb Alpern 的实作报道，核对夏季法棍、摩擦因子反算及文末面包师日志段落。[Determining the friction factor](https://www.kingarthurbaking.com/blog/2018/08/27/determining-the-friction-factor-in-baking) | 作者给出该锅室、粉、poolish、水、实测出缸五项读数；受访面包师会查阅历史揉面记录选水温。 | 以该锅构成独立实测示例，记录设备、档位、时间、面量。该实例的精确档位/面量在对应叙述中未给，且仅有一锅。 |
| 搜索并检查 Gisslen 第七版 PDF 的索引页内容，PDF 直开请求未成功。章节 “Understanding Yeast Doughs” 的 “Water Temperature” 段落。[Professional Baking, 7th ed.](https://resources.escoffier.edu/textbooks/gisslen/professional_baking7th.pdf#page=151) | 教材按机型、批量及面团类型解释摩擦差异。 | 工艺卡要求标明面团、设备、搅拌程序和面量，由使用者决定再做同一工艺是否合适。经验式没有模拟面粉吸水率和额外配料的热容。 |

需求依据是实作报道中面包师对比前后批次的陈述。由此推断，小型烘焙厨房会需要按相同工艺查照、能交接的用水单；项目尚无独立厨房用户试用。仓库近邻的 README 显示 Mix Ticket 按配方和产量生成称料单，Oven Tide 用炉温与发酵窗口进行排程游戏。本项目从出缸实测反求水温，输入和验收都围绕搅拌工序。

`published-readings.json` 摘录上述两篇 King Arthur 文献的数值，记录各案例的角色与来源。`examples/published.json` 只纳入可以反求因子的校准读数。两列指南表保留“出版算例”标记，法棍标作“作者报告的试拌”。`examples/training.json` 与 README 中的本店示例均为构造数据。
