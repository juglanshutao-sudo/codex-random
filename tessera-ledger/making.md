# 制作记录

2026-11-30 UTC。选题、视觉和工程取舍由 Codex 按本轮委托决定。验收由代理与自动化工具完成。

## 从仓库里找空位

起始快照共有 36 个项目，根索引当时只列出《透物室》。逐项查看 README 后，初选考虑过纸上小志、桥梁振动模拟、字幕断行器、潮池观察、绳结构图和字距小游戏。纸上小志和字幕工具都有可独立核对的输出，前者能用实体阅读顺序和打印尺寸验证，于是先制作了折本原型。[起始仓库快照](https://github.com/juglanshutao-sudo/codex-random/tree/5d87c7ed7ab445449f55115382a32738ce337ae8)

保存前，其他工作已将《褶页》提交到远端，它同样编辑八页小志、拼版、剪折成册。按说明书的去重标准调整了一次方向，保留本轮原创蛾图，改为有库存约束的马赛克配砖。参考图、各色库存是输入，逐格分配方案、缺口和用料账是输出。原型留在制作工作区，本项目目录交付配砖工具。之后新增的检索、分水岭、潮汐、纸盘动画和虫口估算作品也在保存前核对过。[并发新增的《褶页》](https://github.com/juglanshutao-sudo/codex-random/tree/89bcf10286a2a473cc5bd062b1086865ec148b88/foldroom) · [保存前的第二次仓库快照](https://github.com/juglanshutao-sudo/codex-random/tree/1d3e65957b55fd9fcceddff72faed97f78daed86)

配砖题最重要的风险是材料不足时的决策能否解释和复验。先用三块砖的已知样例验证应优先把稀缺色留给替换损失最大的格子，再比较多色受限的小问题与穷举结果。最后用 SciPy 的独立算法对照 600 组问题。作品面向想试配色和清点材料的人，此用途是创作假设，未做受试者研究。

## 设计取舍与复核

比较了四种界面。通栏壁画能看清图案，但材料表需卷屏；表格优先适合盘点，但换色位置太远；底图与结果并排便于比较，但编号在手机上太小。最终采用制作台：图样居左，库存逐色列在右边，原图按需对照。手机将库存移到下方，并在表末保留换色与缺砖计数和回图入口。

参数分三层：尺寸改变需求，库存改变分配，视图与高亮只改变显示。实际截图盲审发现，红框含义、缺砖统计单位和手机改库存后的回看路径需要更清楚。现用实样图例区分换色与缺砖，点格可读行列和替代色。真实输入测试另查出小尺寸棋盘的过度平滑与长文件名遮挡按钮，均修复后重测。

工程以 Superpowers 为主流程；资料查询、图版、分配器、施工图、独立数值对照、浏览器验收及盲审按依赖分批协作。主智能体负责两次选题判断、共用接口、集成、实测与远端保存。

- 采用 PM Skills 的候选发散、关键假设和验证排序。版本 2.3.0。[原作者版本](https://github.com/phuryn/pm-skills/tree/9af7bfd0bc47fdad43c2eaa7a43cd13918e7aaef/pm-product-discovery/skills)
- 采用 codex-designer 的四向设计探索、实际截图复核和减法打磨。使用当前环境的 Chromium 与独立评审上下文。[设计方法](https://github.com/juglanshutao-sudo/codex-designer/blob/30fd4480cece26d14b5951741f4b0d47048d07bc/references/design-methodology.md) · [细节检查](https://github.com/juglanshutao-sudo/codex-designer/blob/30fd4480cece26d14b5951741f4b0d47048d07bc/references/craft-patterns.md)
- 采用 Superpowers 的小范围分工、测试先行、独立审查与完成前验证。版本 7.0.2。[上游工作流](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/README.md)
