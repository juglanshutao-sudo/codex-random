# 需求与对照

2026-12-02 查阅以下公开网页正文与手册 PDF。直接观察为资料呈现的功能和说明。改版时希望一次兼顾多个花样岛、对照原新针号的需求来自这些做法与项目目标的推断，未做用户访谈或实物织样试验。

| 参照与查看方法 | 直接观察 | 本项目的选择与差距 |
|---|---|---|
| [Thously](https://thously.com/en/knitting-increase-decrease/) ，读取网页的 60→69 算例及耗针方法段落 | 以原针消耗和行末针数核对 M1、kfb、k2tog，另提到构造计划时须考虑边针 | 生成器实际累加每步消耗及产量，并把边针和多段花样作为输入。Thously 还安排多行袖片及圈织，本项目只处理平织的一行。 |
| [Rowloft](https://rowloft.com/increase-decrease-calculator) ，读取平织间距、短针谱与跟踪针位说明 | 平织将首尾间距近似取半，给出 60 到 66 的短针谱并提示用记号扣定位 | 采用等段中点目标，允许保护区迫使锚点移位。逐段列出可勾选的文字及针号；V1 对长行没有压缩重复组，不能关联整份 PDF 原图。 |
| [Utah State University Extension 4-H Handbook](https://extension.usu.edu/utah4h/files/knitting-handbook.pdf#page=17) ，读取 PDF 17–19 页，按 PDF 阅读器页码 | 示范如何在单枚旧针前后各织一次，横线加针和两针并一针各有独立讲解 | 按三种实际针法建立映射并写出术语，花样段依已有图解织。手册有逐步手部示意，工作纸只演示针数和针位。 |

批次工单在目录与登记中查到的近邻包括 gauge-shaper 的跨行边缘塑形和 stitch-grammar 的已有针谱校核。这里输入本行目标及保留区间，结果是新生成的操作位置和可抄用说明。近邻比较依据批次检索摘要，没有实测近邻软件。

界面使用[指定提交的 Codex Designer](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)，通过 GitHub 文件接口阅读 SKILL、design-methodology、craft-patterns 与纸面目录示例；四个方向及取舍见[阶段记录](STAGES.md)。

## V3 工作流对照

Rowloft 在同一篇说明中把原图与分组计数相联系，还建议用标记保持自己在针谱中的位置。V1 独立评审的腰线与袖口两件衣片复现了换件后丢失位置。V3 允许以衣片为单位选回针数组合和勾选位置，纸样库同时列出手法与进度，复验用两件衣片和一份进度副本。原图仍由织者另行保管。[Rowloft 的纸样与跟踪说明](https://rowloft.com/increase-decrease-calculator)
