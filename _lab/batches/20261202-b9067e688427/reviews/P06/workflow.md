# P06 独立工作流评审 · V1 需修订

冻结提交 bc898a02397504725edfb250c4d0876a0bd3454b，批次 20261202-b9067e688427。先看桌面和手机界面。绿色条纹让人能沿旧列追到新列，橘色并针显示两针合一。手机页码可见，两图的衣片和手法不同，因此单凭截图不能验证同一纸样在两端一致。[盲看记录](blind-workflow.txt)

**高优先级：旧页面勾选一项，能悄然抹掉新保存的纸样。** 把 24→21 的 Waist 保存，勾第一段，刷新见 1/12。用第二页打开同一已存衣片。在第一页生成并保存另一件 60→69 的 New sleeve，然后在第二页给旧 Waist 勾第二段。刷新第一页，New sleeve 消失，回到 Waist 2/12。整个过程没有冲突提示。V2 应在进度自动保存前识别磁盘存档版本或纸样身份，过期时保留已保存的新衣片。V3 同时复验两页编辑同一纸样不同进度、换纸样和保存失败后的导出。[实测日志](workflow-evidence/run.txt) · [重新打开的结果](workflow-evidence/overwritten.png)

**真实算例与被保护的花样。** 手工输入 Thously 公开的平织无花样例 60→69 M1，九个增针间隙为 3、10、17、23、30、37、43、50、57，与公开针谱相同。另在 24 针两端各一边针、6–9 和 15–18 两个花样岛上，逐个生成 M1、kfb、k2tog。三种均耗 24 针，分别产 27、27、21 针。逐针 JSON 验出保留列一对一且没有操作消耗它们。8→7、自由针全隔离的无解例给出范围 8–8 并禁用保存，修正后能继续。保存后的勾选可单页恢复。实际生成的 PDF 标出第一段已织、四针花样移至新 5–8 和 13–16，纸本可直接跟织。公开计算器还提供袖片多行规划，本项目验证的是平织单行。没有实物织样试穿数据。[公开算例](https://thously.com/en/knitting-increase-decrease/) · [实测映射](workflow-evidence/k2tog.json) · [实测纸样 PDF](workflow-evidence/waist.pdf)

复验命令为 `python workflow-evidence/webcheck.py /path/to/motif-shaping /tmp/p06-v1-review`，需 Python、Playwright、/usr/bin/chromium 和本机回环。V1 脚本含对旧页覆盖问题的断言。
