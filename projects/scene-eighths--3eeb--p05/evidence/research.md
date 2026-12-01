# 为什么算八分之一页

P05 服务持有 Fountain 草稿的副导演和制片协调员。交付物是按场号列出的估页工单，随附能核对每行归属的排版文本。考察日期为 2026-12-01。下表依据公开资料，没有进行用户访谈或实测第三方产品。

| 参照与需求依据 | 本项目可观察的改善、对照范围 |
| --- | --- |
| StudioBinder 帮助中心 2026-06-12 说明，导入排版稿后条板用八分之一页表示每场篇幅；其分解教程还记录了传统制作中用尺和铅笔标记纸页的做法。[条板工作流](https://support.studiobinder.com/en/articles/2983176-how-are-pages-calculated-on-stripboards) · [纸面分解](https://www.studiobinder.com/blog/free-script-breakdown-sheet/) | 直接处理草稿中的场次，一次导出场号、角色、位置、八分位和取整差额。可以把 CSV 交给制片协调员继续编排。 |
| Final Draft 的分场报告按八分位显示篇幅，其 2023-12-11 帮助页给出使用入口。[Scene Report](https://kb.finaldraft.com/hc/en-us/articles/15573818336148-Can-Final-Draft-report-on-eighths-of-pages) | 成果用逐场报表交接；每场保留物理页内行段，区分正文份额与逐场取整之和。商业排版档、锁页功能及其算法另有实现。 |
| Fountain 官方规范列出强制场头、场号、角色、对白、注释与显式分页。[Fountain 语法](https://fountain.io/syntax/) | 文件直接来自文本编辑器。为避免使用未知排版参数估算，固定一套排版档，记录版本、字符宽度、跨页规则和范围。 |

副导演的亲历文章提醒，动作复杂度使页数难以直接代表摄影时间。工具只计算草稿的篇幅。它适合拿新稿重新核对空间变化，最终锁页本、现场时长和工种需求仍由主创或制片确认。[MovieMaker 副导演工作记录](https://www.moviemaker.com/whats-in-an-eighth-assistant-director/)

## 立项与验收

工作目录为 `projects/scene-eighths--3eeb--p05`，项目负责人为 P05。使用者在含多个场号和长对白的 Fountain 文件上运行 CLI，查看每场保守八分数、逐页分布与人物，再把可开合重读的 CSV、JSON 和逐行分页稿收在一个导出目录。目标改进是省去逐页画尺和二次抄录的操作，当前没有测量人工节省的分钟数。

重点难题为跨页对白的续接及页尾空白归属、显式分页与中英文字符折行、以及逐场取整累积。最大不确定性是给定规则的估数能否从可见稿面独立复算。V0 用有理数累计作独立对照；验收检查具体页行、文本保留、跨页场数、角色列表、取整误差以及错误后的可重跑性。CLI 只需 Python 3 标准库，运行时不调用网络或商业软件。
